#!/usr/bin/env python3
"""render.py - one command per stage of the pipeline.

  python3 render.py sheet  --spec examples/kite/spec.json     # approval sheet only
  python3 render.py film   --spec examples/kite/spec.json     # the film
  python3 render.py audit  --spec examples/kite/spec.json     # sample the film, write audit.md
  python3 render.py still  --spec ... --beat b3 --t 2.5       # one full-size frame

The order is not optional: sheet, then approval, then film, then audit, then
fix, then deliver. See references/review-gates.md.
"""

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PIL import Image, ImageDraw

from kit import audio, audit as audit_mod, canvas, captions, encode, sheet as sheet_mod, timing


def load_scenes(spec_path, spec):
    scenes_path = spec.get("scenes") or "scenes.py"
    if not os.path.isabs(scenes_path):
        scenes_path = os.path.join(os.path.dirname(os.path.abspath(spec_path)), scenes_path)
    name = "film_scenes_%d" % abs(hash(scenes_path))
    spec_obj = importlib.util.spec_from_file_location(name, scenes_path)
    mod = importlib.util.module_from_spec(spec_obj)
    spec_obj.loader.exec_module(mod)
    return mod.SCENES


def prepare(spec_path):
    spec = json.load(open(spec_path))
    spec["_dir"] = os.path.dirname(os.path.abspath(spec_path))
    scenes = load_scenes(spec_path, spec)
    t = 0.0
    for beat in spec["beats"]:
        beat["_start"] = t
        secs = timing.beat_seconds(beat)
        beat["_end"] = t + secs
        beat["_len"] = secs
        cards = beat.get("captions")
        if cards == "auto" or cards is None:
            segs = None
            if beat.get("narration"):
                npath = beat["narration"]
                if not os.path.isabs(npath):
                    npath = os.path.join(spec["_dir"], npath)
                beat["narration"] = npath
                segs = audio.voiced_segments(audio.read(npath))
            cards = captions.chunk(beat["line"], 0.0, secs, segs)
        beat["_cards"] = cards
        t += secs
    spec["_length"] = t
    return spec, scenes


_FONTS = {}

# The film's own face, shipped in assets/. Used unless the spec names another.
_ASSET_FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "assets", "fonts", "NotoSansDisplay-Medium.ttf")


def font(spec, size=None):
    """The caption face, loaded once: a font opened per frame is a real cost."""
    path = spec.get("font") or (_ASSET_FONT if os.path.exists(_ASSET_FONT)
                                else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    size = size or spec.get("caption_size", 39)
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = captions.load_font(path, size)
    return _FONTS[key]


def frame_at(spec, scenes, t):
    beat = None
    for b in spec["beats"]:
        if b["_start"] <= t < b["_end"] or b is spec["beats"][-1]:
            beat = b
            if b["_start"] <= t < b["_end"]:
                break
    pal = canvas.palette(beat.get("palette", spec.get("palette_name", "dusk_warm")))
    cam = canvas.Camera(beat["camera"])
    lt = t - beat["_start"]
    fr = canvas.Frame(cam.at(lt))
    fn = scenes[beat["scene"]]
    fn(fr, pal, lt, beat)
    img = canvas.apply_bloom(fr.img, fr.emissive, amount=beat.get("bloom", 0.55))
    img = canvas.look_pass(img, pal, grain=spec.get("grain", 0.030),
                           vignette=beat.get("vignette", 0.32),
                           haze=beat.get("haze", 0.0))
    d = ImageDraw.Draw(img)
    cards = beat.get("_cards", [])
    if cards and not beat.get("no_caption"):
        captions.draw(d, cards, lt, font(spec), pal["ink"])
    return img, beat, pal


def build_audio(spec):
    total = spec["_length"] + 0.4
    n = int(total * audio.SR)
    mix = np.zeros(n, dtype=np.float32)
    voice = np.zeros(n, dtype=np.float32)
    for beat in spec["beats"]:
        start = int(beat["_start"] * audio.SR)
        if beat.get("narration"):
            x = audio.read(beat["narration"])
            mix[start:start + len(x)] += x * 0.92
            voice[start:start + len(x)] += x
        if beat.get("place"):
            bed = audio.place(beat["place"], beat["_len"])
            mix[start:start + len(bed)] += bed * 0.5
        for ev in beat.get("sfx", []):
            name = ev["name"]
            gain = float(ev.get("gain", 0.5))
            fn = audio.SFX.get(name)
            if not fn:
                continue
            dur = ev.get("dur")
            s = fn(dur=dur, gain=gain) if dur else fn(gain=gain)
            off = start + int(float(ev.get("t", 0.0)) * audio.SR)
            end = min(n, off + len(s))
            if off < n:
                mix[off:end] += s[:end - off]
    mix = audio.duck(mix, voice if voice.any() else None, amount=0.5)
    path = os.path.join(tempfile.gettempdir(), "parable_bed.wav")
    audio.write(path, mix)
    return path


def render_film(spec, scenes, out, fps=30, crf=18, preset="fast"):
    bed = build_audio(spec)
    n_frames = int(round(spec["_length"] * fps))
    enc = encode.encoder(out, canvas.W, canvas.H, fps, audio=bed, crf=crf, preset=preset)
    for i in range(n_frames):
        t = i / float(fps)
        img, _, _ = frame_at(spec, scenes, t)
        enc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
        if i % (fps * 5) == 0:
            print("  %.1f / %.1f s" % (t, spec["_length"]), flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    return out


def make_sheet(spec, scenes, out, from_film=None):
    """One frame per beat, numbered, in story order - rendered or grabbed."""
    times = [b["_start"] + b["_len"] * 0.55 for b in spec["beats"]]
    if from_film:
        return sheet_mod.build(from_film, spec["beats"], times, out)
    paths = []
    tmp = os.path.join(tempfile.gettempdir(), "parable_sheet")
    os.makedirs(tmp, exist_ok=True)
    for i, t in enumerate(times):
        img, _, _ = frame_at(spec, scenes, t)
        p = os.path.join(tmp, "b%02d.png" % i)
        img.save(p)
        paths.append(p)
    return sheet_mod.build(None, spec["beats"], times, out, frames=paths)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["sheet", "film", "audit", "still", "all"])
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--beat", default=None)
    ap.add_argument("--t", type=float, default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="fast")
    a = ap.parse_args()

    spec, scenes = prepare(a.spec)
    outdir = a.out or os.path.join(os.path.dirname(os.path.abspath(a.spec)), "out")
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(a.spec))[0]

    if a.stage == "still":
        beat = next(b for b in spec["beats"] if b["id"] == a.beat) if a.beat else spec["beats"][0]
        t = beat["_start"] + (a.t if a.t is not None else beat["_len"] * 0.55)
        img, _, _ = frame_at(spec, scenes, t)
        p = os.path.join(outdir, "still_%s_%.1f.png" % (beat["id"], a.t or 0))
        img.save(p)
        print(p)
        return

    if a.stage in ("sheet", "all"):
        p = make_sheet(spec, scenes, os.path.join(outdir, base + "-sheet.png"))
        print("sheet:", p)

    if a.stage in ("film", "all"):
        film = os.path.join(outdir, base + ".mp4")
        render_film(spec, scenes, film, fps=a.fps, crf=a.crf, preset=a.preset)
        print("film:", film, "%.2f s" % spec["_length"])
        print(encode.probe(film))

    if a.stage in ("audit", "all"):
        film = os.path.join(outdir, base + ".mp4")
        report, defects = audit_mod.run(film, spec, workdir=os.path.join(outdir, "audit"))
        audit_mod.contact_sheet(audit_mod.sample(film, 1, os.path.join(outdir, "audit", "frames")),
                                os.path.join(outdir, base + "-audit-sheet.png"))
        audit_mod.markdown(report, defects, os.path.join(outdir, "audit.md"))
        print("audit:", os.path.join(outdir, "audit.md"))


if __name__ == "__main__":
    main()
