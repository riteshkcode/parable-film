"""audit.py - the check that runs on the finished film, not on the sheet.

Three passes, in the order they were learned:

1. 1 fps sample of the whole film. Every frame is scored for a dead region
   (one flat colour filling a big area), an exposed dark margin, a black or
   empty frame, and a caption that is not where it was in the rest of the
   beat. Anything flagged goes in the list.
2. Caption measurement. Inside every beat, the caption's ink is measured on
   several frames, not one: its centre must be identical, its width inside
   80% of the frame, its rows inside the band. This is the check that catches
   a caption riding the camera.
3. The two-second action worksheet. Every two seconds: what is physically
   happening, against the words being spoken. A row that reads "caption
   only", "camera drift only" or nothing gets rebuilt.

The script can prove the picture is full, the caption is locked and nothing
floats off its ground automatically. It cannot judge whether the picture is
doing what the sentence says - that row is for the agent to fill in, and the
film is not delivered until every row has a real action.
"""

import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .canvas import CAP_BAND, CAP_SAFE, H, W


def sample(film, fps=1, outdir="/tmp/audit_frames"):
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        if f.endswith(".png"):
            os.remove(os.path.join(outdir, f))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", film,
                    "-vf", "fps=%d" % fps, os.path.join(outdir, "f_%05d.png")],
                   check=True)
    names = sorted(f for f in os.listdir(outdir) if f.endswith(".png"))
    return [os.path.join(outdir, n) for n in names]


def _cells(arr, nx=12, ny=20):
    """Per-cell spread. Range, not std: a smooth sky gradient has a low std but
    a real tonal range, and a gradient is not a dead region."""
    h, w = arr.shape[:2]
    cw, ch = w // nx, h // ny
    out = []
    for j in range(ny):
        for i in range(nx):
            blk = arr[j * ch:(j + 1) * ch, i * cw:(i + 1) * cw]
            out.append((i, j, float(blk.max() - blk.min()), float(blk.mean())))
    return out


def score(path):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im).astype(np.float32)
    lum = arr.mean(axis=2)
    cells = _cells(lum)
    flat = [c for c in cells if c[2] < 7.0]
    border = np.concatenate([lum[:10].ravel(), lum[-10:].ravel(),
                             lum[:, :10].ravel(), lum[:, -10:].ravel()])
    return dict(mean=float(lum.mean()), std=float(lum.std()),
                flat_frac=len(flat) / len(cells),
                flat_where=[(c[0], c[1]) for c in flat][:6],
                border=float(border.mean()))


def caption_box(path, colour, tol=14):
    """Where the caption's ink sits in the band.

    A colour match alone catches pale scenery behind the text, so a pixel only
    counts as ink when it is also brighter than its own neighbourhood: that is
    what a stroke on the ground looks like, and a smooth hill does not.
    """
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    band = a[CAP_BAND[0]:CAP_BAND[1] + 1]
    m = (np.abs(band[:, :, 0] - colour[0]) < tol) & \
        (np.abs(band[:, :, 1] - colour[1]) < tol) & \
        (np.abs(band[:, :, 2] - colour[2]) < tol)
    lum = band.mean(axis=2)
    local = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(
        ImageFilter.BoxBlur(5))).astype(np.int16)
    m = m & ((lum - local) > 18)
    ys, xs = np.where(m)
    if len(xs) < 12:
        return None
    # the centre of the ink's bounding box, not its centroid: different cards
    # hold different letters, and a centroid drifts with the glyphs
    x0, x1 = int(xs.min()), int(xs.max())
    return dict(x0=x0, x1=x1, cx=(x0 + x1) / 2.0, width=x1 - x0,
                rows=(int(ys.min()) + CAP_BAND[0], int(ys.max()) + CAP_BAND[0]))


def run(film, spec, workdir="/tmp/audit", verbose=True):
    """Returns (report dict, list of defect strings)."""
    frames = sample(film, 1, os.path.join(workdir, "frames"))
    pal = spec.get("palette", {})
    ink = tuple(pal.get("ink", (240, 230, 210)))
    defects, rows = [], []

    # --- pass 1 + 2
    by_beat = {}
    for i, p in enumerate(frames):
        t = float(i)
        sc = score(p)
        beat = _beat_at(spec, t)
        cap = caption_box(p, ink)
        by_beat.setdefault(beat["id"], []).append((t, cap))
        flags = []
        if sc["mean"] < 14:
            flags.append("black or near-empty frame")
        if sc["std"] < 4:
            flags.append("flat frame")
        if sc["flat_frac"] > 0.18:
            flags.append("dead region: %d%% of the frame is one flat colour"
                         % round(sc["flat_frac"] * 100))
        if sc["border"] < 10:
            flags.append("exposed dark margin at the frame edge")
        if cap is None:
            flags.append("no caption ink in the band")
        else:
            # the band must be composed empty: what is behind the words counts
            band = np.asarray(Image.open(p).convert("L")).astype(np.float32)[CAP_BAND[0]:CAP_BAND[1] + 1]
            mask = np.ones(band.shape, dtype=bool)
            mask[:, max(0, cap["x0"] - 12):min(W, cap["x1"] + 12)] = False
            if mask.sum() > 200 and band[mask].std() > 16:
                flags.append("caption band is busy: something sits behind the words")
            if cap["x0"] < 8 or cap["x1"] > W - 8:
                flags.append("caption touches the frame edge")
            elif (cap["x1"] - cap["x0"]) > CAP_SAFE:
                flags.append("caption wider than 80% of the frame")
        rows.append(dict(t=t, beat=beat["id"], cap=cap, sc=sc, flags=flags))
        for f in flags:
            defects.append("t=%.0fs %s: %s" % (t, beat["id"], f))

    # caption lock: within a beat the centre must not move
    lock = {}
    for bid, items in by_beat.items():
        cs = [c["cx"] for _, c in items if c]
        if len(cs) >= 3:
            lock[bid] = dict(n=len(cs), spread=float(max(cs) - min(cs)))
            if max(cs) - min(cs) > 6:
                defects.append("%s: caption centre moves %.1f px inside the beat "
                               "(it is riding the camera)" % (bid, max(cs) - min(cs)))

    # --- pass 3: the two-second action worksheet
    worksheet = []
    for beat in spec["beats"]:
        t0 = beat["_start"]
        t1 = beat["_start"] + beat["_end"] - beat["_start"]
        t = t0
        while t < t1 - 0.01:
            cap = caption_at(spec, beat, t - beat["_start"])
            action = beat.get("action_at", {})
            key = "%.0f" % t
            what = (action.get(str(int(t - t0))) or action.get(key)
                    or beat.get("action", ""))
            worksheet.append(dict(t=t, beat=beat["id"], caption=cap, action=what))
            t += 2.0
    for w in worksheet:
        if not w["action"] or w["action"].strip().lower() in (
                "camera drift only", "caption only", "nothing", "-"):
            defects.append("t=%.0fs %s: no physical action declared for this row"
                           % (w["t"], w["beat"]))

    report = dict(frames=len(frames), lock=lock, worksheet=worksheet, rows=rows)
    if verbose:
        print("audit: %d frames sampled, %d defects" % (len(frames), len(defects)))
        for d in defects:
            print("  -", d)
    return report, defects


def _beat_at(spec, t):
    for b in spec["beats"]:
        if b["_start"] <= t < b["_start"] + (b["_end"] - b["_start"]):
            return b
    return spec["beats"][-1]


def caption_at(spec, beat, t):
    for c in beat.get("_cards", []):
        if c["start"] <= t < c["end"]:
            return c["text"]
    return ""


def contact_sheet(frames, out, cols=8, thumb=135):
    rows = (len(frames) + cols - 1) // cols
    th = int(thumb * H / W)
    sheet = Image.new("RGB", (cols * thumb, rows * th), (12, 12, 14))
    for i, p in enumerate(frames):
        im = Image.open(p).convert("RGB").resize((thumb, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * thumb, (i // cols) * th))
    sheet.save(out)
    return out


def markdown(report, defects, path):
    L = ["# Audit", "", "Sampled the finished film at 1 fps.", ""]
    L.append("## Defects")
    L.append("")
    if defects:
        L += ["- " + d for d in defects]
    else:
        L.append("None found by the automatic passes. The action worksheet below still has to be read.")
    L += ["", "## Caption lock (centre spread inside each beat, px)", ""]
    for bid, v in report["lock"].items():
        L.append("- %s: %.1f px over %d frames" % (bid, v["spread"], v["n"]))
    L += ["", "## Two-second action worksheet", "",
          "| t | beat | caption on screen | what is physically happening | ok |",
          "|---|---|---|---|---|"]
    for w in report["worksheet"]:
        L.append("| %.0fs | %s | %s | %s |  |" % (w["t"], w["beat"], w["caption"], w["action"]))
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    return path
