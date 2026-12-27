"""scenes.py - the demo film, beat by beat.

Every film is written this way: one function per beat, drawn in world
coordinates, animated from the beat's local time t. The kit does the camera,
the captions, the look, the sound, the encode and the audit; the scenes are
where the story is drawn.

Copy this file for a new film and replace the beats.
"""

import math

from kit import canvas
from kit.canvas import (FLOOR_Y, ink_ellipse, ink_line, ink_poly, limb, shadow,
                        glow, mix, shade)
from kit import figures


# ------------------------------------------------------------------ helpers

def kite(fr, pal, x, y, s=1.0, angle=0.0, tail=0.0, colour=None, seed=3):
    """A kite: diamond sail, cross sticks, a tail with bows."""
    colour = colour or (232, 120, 96)
    ink = pal["ink"]
    lw = max(1, int(fr.s(2.6)))
    ca, sa = math.cos(angle), math.sin(angle)

    def R(px, py):
        return (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)

    pts = [R(0, -64), R(46, 0), R(0, 64), R(-46, 0)]
    ink_poly(fr, pts, colour, ink, lw, seed=seed)
    ink_line(fr, [R(0, -64), R(0, 64)], mix(colour, ink, 0.5), max(1, lw - 1), seed=seed + 1)
    ink_line(fr, [R(-46, 0), R(46, 0)], mix(colour, ink, 0.5), max(1, lw - 1), seed=seed + 2)
    # tail
    tx, ty = R(0, 64)
    tp = [(tx, ty)]
    for i in range(1, 5):
        tp.append((tx - i * 13 * s + math.sin(tail + i) * 12 * s,
                   ty + i * 22 * s + math.cos(tail * 1.3 + i) * 6 * s))
    ink_line(fr, tp, ink, max(1, lw - 1), seed=seed + 3)
    for i in (1, 3):
        bx, by = tp[i]
        ink_poly(fr, [(bx - 7 * s, by), (bx, by - 9 * s), (bx + 7 * s, by),
                      (bx, by + 9 * s)], mix(colour, (255, 240, 220), 0.4), ink,
                 max(1, lw - 2), seed=seed + 4 + i)


def village(fr, pal, y=FLOOR_Y - 20, t=0.0, n=5, seed=21):
    """Rooftops behind the hill line so the village reads as a village.

    Placed against the caption band, not the floor line: at this camera the
    village must stay above the band in every frame of the beat.
    """
    import random
    rng = random.Random(seed)
    y = min(y, fr.band_top_world() - 150)
    for i in range(n):
        x = 90 + i * 210 + rng.uniform(-30, 30)
        s = rng.uniform(0.45, 0.72)
        house(fr, pal, x, y + rng.uniform(-10, 14), s, windows=1,
              lit=rng.uniform(0.4, 1.0), t=t)


def house(fr, pal, x, y, s=1.0, windows=2, lit=1.0, t=0.0):
    canvas.house(fr, pal, x, y, s, windows=windows, lit=lit, t=t)


def wind_streaks(fr, pal, t, n=7, y0=520, y1=1200, seed=31):
    """A few drifting strokes: the air is never empty."""
    import random
    rng = random.Random(seed)
    for i in range(n):
        y = rng.uniform(y0, y1)
        speed = rng.uniform(60, 140)
        x = (rng.uniform(-200, 1200) + t * speed) % 1500 - 200
        L = rng.uniform(40, 120)
        ink_line(fr, [(x, y), (x + L, y - 6), (x + L * 1.6, y - 3)],
                 mix(pal["ink"], pal["sky_low"], 0.55), max(1, int(fr.s(1.8))),
                 seed=seed + i, alpha=110)


def hill_world(fr, pal, t, blossom=True, lit_windows=1.0):
    canvas.sky(fr, pal, t, clouds=3)
    canvas.hills(fr, pal, layers=3, t=t, horizon=1210)
    village(fr, pal, FLOOR_Y - 78, t=t, n=5)
    canvas.ground(fr, pal, t)
    wind_streaks(fr, pal, t)


# ------------------------------------------------------------------ beats

def b1(fr, pal, t, beat):
    """Evening on the hill: the boy, the kite high, the string taut."""
    hill_world(fr, pal, t)
    # the boy leans back against the pull of the string
    figures.person(fr, pal, 470, 1360, h=380, facing=1, lean=-0.10,
                   arm_l=(-0.55, 0.25), arm_r=(0.9, -0.55),
                   leg_l=(0.10, 0.06), leg_r=(-0.12, 0.02),
                   head_turn=0.3, seed=4)
    # the string: a curve, never a straight line
    limit = fr.band_top_world() - 20
    pts = [(520, 1235), (600, 1120), (690, 980), (760, 860)]
    pts = [(x, min(y, limit)) for x, y in pts]
    ink_line(fr, pts, mix(pal["ink"], pal["ground"], 0.25), max(1, int(fr.s(2))), seed=9)
    bob = math.sin(t * 1.7) * 12
    kite(fr, pal, 790 + bob * 0.6, 800 + bob, s=1.15,
         angle=math.sin(t * 1.3) * 0.14, tail=t * 2.2)
    # a second, smaller kite far off so the sky is not empty
    kite(fr, pal, 300, 520, s=0.5, angle=-0.2, tail=t * 1.6,
         colour=(150, 160, 210), seed=17)
    figures.bird(fr, pal, 250 + t * 30, 700, s=0.8, facing=1, wing=0.4 + 0.3 * math.sin(t * 6))


def b2(fr, pal, t, beat):
    """The string snaps: the kite tumbles away over the trees."""
    hill_world(fr, pal, t)
    figures.person(fr, pal, 430, 1360, h=380, facing=1, lean=0.06,
                   arm_l=(-1.2, 0.5), arm_r=(1.4, 0.2),
                   leg_l=(0.16, 0.02), leg_r=(-0.06, 0.10),
                   head_turn=0.5, mouth=0.4, seed=5)
    # the loose end of the string whips and falls
    ph = min(1.0, t / 1.6)
    limit = fr.band_top_world() - 24
    ink_line(fr, [(470, 1235), (470 + 60 * math.sin(t * 9) * (1 - ph),
                                min(1235 + 130 * ph, limit)),
                  (470 - 40 * (1 - ph), min(1250 + 220 * ph, limit))],
             mix(pal["ink"], pal["ground"], 0.3), max(1, int(fr.s(2))), seed=11)
    # the kite: tumbles right and up, then drops behind the trees
    kx = 700 + 210 * min(t, 3.0)
    ky = 780 - 120 * math.sin(min(t, 3.0) / 1.4) + 60 * max(0.0, t - 2.2) ** 2
    kite(fr, pal, kx, ky, s=1.05 - 0.12 * min(t, 3.0),
         angle=t * 2.6, tail=t * 3.0, seed=13)
    canvas.tree(fr, pal, 900, FLOOR_Y + 30, s=1.25, t=t, blossom=False, seed=6)
    figures.bird(fr, pal, 300 + t * 55, 760 - t * 12, s=0.8, facing=1,
                 wing=0.5 + 0.4 * math.sin(t * 7))


def b3(fr, pal, t, beat):
    """Next evening: no kite, and the boy standing where the wind is."""
    hill_world(fr, pal, t)
    figures.person(fr, pal, 540, 1360, h=380, facing=1, lean=0.02,
                   arm_l=(-0.05, 0.12), arm_r=(0.06, 0.10),
                   leg_l=(0.03, 0.0), leg_r=(-0.03, 0.02),
                   head_turn=0.7, brow=0.5, seed=7)
    # his hands are empty: the string is gone, only the wind moves
    wind_streaks(fr, pal, t * 1.4, n=9, y0=560, y1=1300, seed=44)
    canvas.tree(fr, pal, 880, FLOOR_Y + 20, s=1.1, t=t, blossom=False, seed=8)
    figures.bird(fr, pal, 220 + t * 22, 640, s=0.7, facing=1, wing=0.35 + 0.3 * math.sin(t * 5))


def b4(fr, pal, t, beat):
    """Dawn: a new kite out of newspaper, and a looser hand on the string."""
    hill_world(fr, pal, t)
    figures.person(fr, pal, 480, 1360, h=380, facing=1, lean=-0.04,
                   arm_l=(-0.35, 0.15), arm_r=(0.7, -0.35),
                   leg_l=(0.06, 0.03), leg_r=(-0.05, 0.02),
                   head_turn=0.25, brow=-0.2, seed=10)
    limit = fr.band_top_world() - 20
    pts = [(530, 1240), (610, 1130), (700, 1000), (770, 890)]
    pts = [(x, min(y, limit)) for x, y in pts]
    ink_line(fr, pts, mix(pal["ink"], pal["ground"], 0.25), max(1, int(fr.s(2))), seed=12)
    bob = math.sin(t * 1.2) * 16
    kite(fr, pal, 800 + bob * 0.5, 830 + bob, s=1.1,
         angle=math.sin(t * 1.1) * 0.18, tail=t * 1.8,
         colour=(226, 146, 96), seed=15)
    figures.bird(fr, pal, 320 + t * 26, 700, s=0.75, facing=1, wing=0.45 + 0.35 * math.sin(t * 6))
    figures.bird(fr, pal, 900 - t * 20, 560, s=0.6, facing=-1, wing=0.5 + 0.3 * math.sin(t * 5 + 1))


SCENES = {"kite:b1": b1, "kite:b2": b2, "kite:b3": b3, "kite:b4": b4}
