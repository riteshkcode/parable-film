"""sheet.py - the approval sheet: one frame per beat, in story order.

The sheet is what goes in front of the person before any film is rendered.
It is numbered so a note can be as short as "beat 6". It is also the only
view that shows every place in the film at once, which is why the audit
afterwards still has to sample the film itself: one frame per beat can never
show a pose that breaks between frames.
"""

import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

from .canvas import W, H

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]


def _font(size, bold=False):
    for p in FONT_CANDIDATES:
        p = p.replace("Regular", "Bold") if bold else p
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def grab(film, times, outdir):
    os.makedirs(outdir, exist_ok=True)
    paths = []
    for i, t in enumerate(times):
        p = os.path.join(outdir, "sheet_%02d.png" % i)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % t,
                        "-i", film, "-frames:v", "1", p], check=True)
        paths.append(p)
    return paths


def build(film, beats, times, out, cols=3, cell_w=340, label_h=84, bg=(16, 16, 18), frames=None):
    if frames is None:
        frames = grab(film, times, os.path.join(os.path.dirname(out), "_sheetframes"))
    cell_h = int(cell_w * H / W)
    rows = (len(frames) + cols - 1) // cols
    pad = 18
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = rows * (cell_h + label_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), bg)
    d = ImageDraw.Draw(sheet)
    f_num = _font(30, bold=True)
    f_line = _font(21)
    for i, p in enumerate(frames):
        r, c = divmod(i, cols)
        x = pad + c * (cell_w + pad)
        y = pad + r * (cell_h + label_h + pad)
        im = Image.open(p).convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + cell_w, y + cell_h], outline=(70, 70, 76), width=2)
        # number badge
        d.ellipse([x + 10, y + 10, x + 62, y + 62], fill=(18, 18, 20), outline=(240, 236, 226), width=3)
        tw = d.textlength(str(i + 1), font=f_num)
        d.text((x + 36 - tw / 2, y + 20), str(i + 1), font=f_num, fill=(240, 236, 226))
        line = beats[i].get("line", "")
        words = line.split()
        rows_txt, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f_line) > cell_w - 16:
                rows_txt.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            rows_txt.append(cur)
        for k, txt in enumerate(rows_txt[:3]):
            d.text((x + 8, y + cell_h + 10 + k * 24), txt, font=f_line, fill=(206, 202, 194))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    return out
