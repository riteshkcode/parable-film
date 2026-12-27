#!/usr/bin/env python3
"""cast_sheet.py - the cast, drawn large, before any beat is built.

The films were held to "nothing may look like a stick figure", so the cast is
checked first: each character drawn full size on its own ground. If a figure
does not read here it will not read at phone size either.

    python3 cast_sheet.py /downloads/cast-sheet.png
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

from kit import canvas, figures

CELL_W, CELL_H = 500, 760
LABEL = 46


def main(out="/downloads/cast-sheet.png"):
    pal = canvas.palette("dusk_warm")
    bg = (240, 234, 222)
    grid = Image.new("RGB", (2 * CELL_W + 60, 2 * (CELL_H + LABEL) + 60), bg)
    d = ImageDraw.Draw(grid)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)

    cast = [
        ("person", lambda fr: figures.person(fr, pal, 300, 1500, h=620, facing=1,
                                             arm_l=(-0.30, 0.45), arm_r=(0.55, 0.35),
                                             mouth=0.3, seed=3), (60, 830, 540, 1580)),
        ("bird", lambda fr: figures.bird(fr, pal, 300, 1450, s=3.0, facing=1, wing=0.95,
                                         seed=4, perched=False), (60, 1180, 540, 1520)),
        ("goat", lambda fr: figures.goat(fr, pal, 340, 1500, s=1.9, facing=1,
                                         legs=(0.5, -0.3), scar=True, seed=5),
         (40, 900, 580, 1560)),
        ("cat", lambda fr: figures.cat(fr, pal, 300, 1500, s=2.4, facing=1, stalk=True,
                                       tail=0.6, seed=6), (40, 1130, 560, 1560)),
    ]
    for i, (name, fn, box) in enumerate(cast):
        fr = canvas.Frame((540, 960, 1.0))
        fn(fr)
        crop = fr.img.crop(box)
        crop = crop.resize((CELL_W, CELL_H), Image.LANCZOS)
        col, row = i % 2, i // 2
        x = 20 + col * (CELL_W + 20)
        y = 20 + row * (CELL_H + LABEL + 20)
        d.text((x + 4, y), name, font=f, fill=(40, 40, 44))
        grid.paste(crop, (x, y + LABEL - 12))
        d.rectangle([x, y + LABEL - 12, x + CELL_W, y + LABEL - 12 + CELL_H],
                    outline=(150, 144, 136), width=2)
    grid.save(out)
    print(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
