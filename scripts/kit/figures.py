"""figures.py - people and animals, built from joint chains.

The rule the films are judged on: nothing reads as a stick figure. Every
figure here is a body with thickness, a head with a face, limbs that bend at
the right joint, hands with a thumb, feet with a heel and a toe, and a
contact shadow. Poses are parameters, so a beat can animate them over time.
"""

import math
import random

from .canvas import (FLOOR_Y, ink_ellipse, ink_line, ink_poly, limb, shadow,
                     mix, shade)


# ------------------------------------------------------------------ person

def person(fr, pal, x, y, h=430, facing=1, lean=0.0, arm_l=(-0.15, 0.35),
           arm_r=(0.2, 0.55), leg_l=(0.05, 0.0), leg_r=(-0.05, 0.05),
           head_turn=0.0, mouth=0.0, brow=0.0, seed=1, hair="short",
           cloth=None, sitting=False):
    """A full drawn figure. (x, y) is where the feet meet the ground.

    angles are radians, positive = forward for a figure facing +x.
    arm_* = (upper arm angle from vertical, elbow bend)
    leg_* = (thigh angle from vertical, knee bend)
    """
    cloth = cloth or shade(pal["hill_near"], 1.15)
    skin = mix(pal["ink"], pal["ground_lit"], 0.45)
    ink = pal["ink"]
    lw = max(1, int(fr.s(max(2.0, h / 150.0))))

    hip_y = y - h * (0.46 if not sitting else 0.26)
    sho_y = y - h * 0.82
    head_r = h * 0.078
    head_y = sho_y - h * 0.085

    shadow(fr, x, y, h * 0.20, h * 0.045, strength=80)

    def leg(ang, knee, side):
        hx = x + side * h * 0.055
        a1 = ang * facing
        knee_x = hx + math.sin(a1) * h * 0.24
        knee_y = hip_y + math.cos(a1) * h * 0.24
        a2 = (ang - knee) * facing
        ank_x = knee_x + math.sin(a2) * h * 0.235
        ank_y = knee_y + math.cos(a2) * h * 0.235
        limb(fr, [(hx, hip_y), (knee_x, knee_y), (ank_x, ank_y)],
             [h * 0.105, h * 0.076, h * 0.052], shade(cloth, 0.92), ink, lw,
             seed=seed + side + 3)
        # foot: heel and toe, not a capsule
        toe = h * 0.085 * facing
        ink_poly(fr, [(ank_x - h * 0.028, ank_y - h * 0.004), (ank_x + toe, ank_y + h * 0.006),
                      (ank_x + toe * 0.88, ank_y + h * 0.034),
                      (ank_x - h * 0.034, ank_y + h * 0.038)],
                 shade(pal["ground"], 0.42), ink, lw, seed=seed + 9 + side)
        ink_line(fr, [(ank_x + toe * 0.1, ank_y + h * 0.006),
                      (ank_x + toe * 0.1, ank_y + h * 0.034)],
                 shade(pal["ground"], 0.3), max(1, lw - 1), seed=seed + 40 + side)

    leg(leg_l[0], leg_l[1], -1)
    leg(leg_r[0], leg_r[1], 1)

    # torso with a chest, a waist and a hip break
    lean_x = math.sin(lean) * h * 0.10
    ink_poly(fr, [(x - h * 0.100, sho_y + h * 0.035 + lean_x),
                  (x - h * 0.062, sho_y - h * 0.006 + lean_x),
                  (x - h * 0.018, sho_y + h * 0.012 + lean_x),
                  (x + h * 0.018, sho_y + h * 0.012 + lean_x),
                  (x + h * 0.062, sho_y - h * 0.006 + lean_x),
                  (x + h * 0.100, sho_y + h * 0.035 + lean_x),
                  (x + h * 0.084, sho_y + h * 0.17),
                  (x + h * 0.072, hip_y + h * 0.02),
                  (x - h * 0.072, hip_y + h * 0.02),
                  (x - h * 0.084, sho_y + h * 0.17)],
             cloth, ink, lw, seed=seed + 1)
    ink_line(fr, [(x - h * 0.06, sho_y + h * 0.12), (x + h * 0.03, hip_y - h * 0.02)],
             shade(cloth, 0.72), max(1, lw - 1), seed=seed + 2)
    ink_line(fr, [(x - h * 0.07, hip_y + h * 0.01), (x + h * 0.07, hip_y + h * 0.01)],
             shade(cloth, 0.7), max(1, lw - 1), seed=seed + 4)

    def arm(ang, bend, side):
        sx = x + side * h * 0.092 + lean_x * 0.8
        sy = sho_y + h * 0.045
        a1 = ang * facing
        ex = sx + math.sin(a1) * h * 0.17
        ey = sy + math.cos(a1) * h * 0.17
        a2 = (ang + bend) * facing
        wx = ex + math.sin(a2) * h * 0.155
        wy = ey + math.cos(a2) * h * 0.155
        limb(fr, [(sx, sy), (ex, ey), (wx, wy)],
             [h * 0.082, h * 0.062, h * 0.040], cloth, ink, lw, seed=seed + 5 + side)
        # hand: palm, a thumb, and a split for the fingers
        hr = h * 0.036
        ink_poly(fr, [(wx - hr * 0.8, wy - hr * 0.3), (wx + hr * 0.8, wy - hr * 0.2),
                      (wx + hr * 0.9, wy + hr * 1.5), (wx - hr * 0.7, wy + hr * 1.5)],
                 skin, ink, max(1, lw - 1), seed=seed + 12 + side)
        ink_line(fr, [(wx - hr * 1.1, wy + hr * 0.2), (wx - hr * 1.4, wy + hr * 1.2)],
                 ink, max(1, lw - 1), seed=seed + 14 + side)
        ink_line(fr, [(wx + hr * 0.2, wy + hr * 1.5), (wx + hr * 0.2, wy + hr * 0.9)],
                 shade(skin, 0.7), 1, seed=seed + 15 + side)
        return (wx, wy)

    hand_far = arm(arm_r[0], arm_r[1], 1)
    hand_near = arm(arm_l[0], arm_l[1], -1)

    # neck
    neck_x = x + math.sin(lean) * h * 0.14 + head_turn * h * 0.03
    limb(fr, [(neck_x, sho_y + h * 0.01), (neck_x + facing * h * 0.012, head_y + head_r * 0.7)],
         [h * 0.05, h * 0.042], skin, ink, lw, seed=seed + 6)

    # head in profile: brow, nose, lips, chin, ear
    hx = neck_x + facing * h * 0.012
    ink_ellipse(fr, hx, head_y, head_r * 0.92, head_r * 1.02, skin, ink, lw,
                seed=seed + 7, jitter=0.8)
    fx = hx + facing * head_r * 0.86
    ink_poly(fr, [(fx - facing * head_r * 0.1, head_y - head_r * 0.12),
                  (fx + facing * head_r * 0.34, head_y + head_r * 0.16),
                  (fx - facing * head_r * 0.02, head_y + head_r * 0.3)],
             skin, ink, max(1, lw - 1), seed=seed + 8, jitter=0.6)
    # lips and chin
    ink_line(fr, [(fx - facing * head_r * 0.05, head_y + head_r * 0.42),
                  (fx + facing * head_r * 0.16, head_y + head_r * 0.46)],
             ink, max(1, lw - 1), seed=seed + 15)
    ink_line(fr, [(fx - facing * head_r * 0.06, head_y + head_r * 0.62),
                  (fx + facing * head_r * 0.10, head_y + head_r * 0.60)],
             ink, max(1, lw - 1), seed=seed + 16)
    # brow carries the beat
    ink_line(fr, [(fx - facing * head_r * 0.32, head_y - head_r * (0.18 + brow * 0.12)),
                  (fx + facing * head_r * 0.02, head_y - head_r * (0.16 + brow * 0.16))],
             ink, max(1, lw - 1), seed=seed + 17)
    # eye
    ex2 = hx + facing * head_r * 0.46
    ink_ellipse(fr, ex2, head_y - head_r * 0.04, head_r * 0.10, head_r * 0.09,
                ink, None, 0, seed=seed + 18)
    # mouth opens for speech
    if mouth > 0.02:
        ink_ellipse(fr, fx - facing * head_r * 0.02, head_y + head_r * 0.48,
                    head_r * 0.12, head_r * (0.06 + 0.12 * mouth),
                    shade(pal["ground"], 0.45), ink, max(1, lw - 1), seed=seed + 19)
    # ear
    ink_ellipse(fr, hx - facing * head_r * 0.55, head_y + head_r * 0.06,
                head_r * 0.18, head_r * 0.24, skin, ink, max(1, lw - 1), seed=seed + 20)
    if hair == "short":
        # a hair line that follows the skull, not a cap sitting on top
        hp = []
        for k in range(9):
            a = math.pi * (0.95 - 0.9 * k / 8.0)
            hp.append((hx + math.cos(a) * head_r * 0.96,
                       head_y - head_r * 0.18 + math.sin(a) * -head_r * 0.92))
        hp.append((hx - facing * head_r * 0.2, head_y - head_r * 0.3))
        ink_poly(fr, hp, shade(pal["ground"], 0.42), ink, max(1, lw - 1),
                 seed=seed + 21, jitter=0.8)
    # collar
    ink_line(fr, [(x - h * 0.07, sho_y + h * 0.03), (x, sho_y + h * 0.055),
                  (x + h * 0.07, sho_y + h * 0.03)],
             shade(cloth, 0.6), max(1, lw - 1), seed=seed + 22)
    return dict(hand_near=hand_near, hand_far=hand_far, head=(hx, head_y))


# ------------------------------------------------------------------ bird

def bird(fr, pal, x, y, s=1.0, facing=1, wing=0.0, tail=0.0, head_up=0.0,
         body=(96, 88, 92), seed=1, perched=True):
    """A bird that reads as a bird: plump body, short tail, pointed beak.

    wing: 0 = folded along the body, 1 = fully extended downstroke. The wing
    folds at the wrist, so a beat can animate upstroke and downstroke.
    """
    ink = pal["ink"]
    lw = max(1, int(fr.s(max(1.6, 2.8 * s))))
    bx = x
    by = y - 24 * s if perched else y
    f = facing
    if perched:
        shadow(fr, x, y + 2, 20 * s, 5 * s, strength=45)
    # tail: short and squared, lifted a little
    ink_poly(fr, [(bx - f * 16 * s, by - 6 * s),
                  (bx - f * (38 + 5 * tail) * s, by - 16 * s - 6 * tail * s),
                  (bx - f * (36 + 5 * tail) * s, by - 6 * s - 4 * tail * s),
                  (bx - f * 14 * s, by + 4 * s)],
             shade(body, 0.86), ink, lw, seed=seed)
    # body: plump at the breast, tapering to the tail
    ink_ellipse(fr, bx, by, 26 * s, 20 * s, body, ink, lw, seed=seed + 1, jitter=0.7)
    ink_ellipse(fr, bx + f * 7 * s, by + 4 * s, 16 * s, 12 * s,
                mix(body, pal["ink"], 0.10), None, 0, seed=seed + 1)
    # wing: shoulder -> wrist -> primaries
    if wing < 0.10:
        # folded: a closed shape lying along the flank, with a folded edge
        ink_poly(fr, [(bx + f * 12 * s, by - 10 * s), (bx + f * 2 * s, by - 16 * s),
                      (bx - f * 14 * s, by - 2 * s), (bx - f * 6 * s, by + 12 * s),
                      (bx + f * 8 * s, by + 6 * s)],
                 shade(body, 1.18), ink, lw, seed=seed + 2)
        ink_line(fr, [(bx + f * 10 * s, by - 8 * s), (bx - f * 12 * s, by + 2 * s)],
                 shade(body, 0.68), max(1, lw - 1), seed=seed + 3)
    else:
        # extended: shoulder, wrist, then a fan of primaries as one silhouette
        A = (bx + f * 12 * s, by - 8 * s)
        B = (bx - f * (4 + 6 * wing) * s, by - (18 + 12 * wing) * s)
        tips = []
        for k in range(4):
            tips.append((B[0] - f * (13 + 3.5 * k) * s,
                         B[1] - (11 - 7 * k) * s - 7 * wing * s))
        C = (bx + f * 2 * s, by + 9 * s)
        ink_poly(fr, [A, B] + tips + [C], shade(body, 1.22), ink, lw, seed=seed + 2)
        for tp in tips:
            ink_line(fr, [B, tp], shade(body, 0.74), max(1, lw - 1), seed=seed + 30)
        ink_line(fr, [A, B], shade(body, 0.8), max(1, lw - 1), seed=seed + 3)

    # head, eye, beak
    hx = bx + f * 23 * s
    hy = by - (13 + 9 * head_up) * s
    ink_ellipse(fr, hx, hy, 14 * s, 13 * s, shade(body, 1.1), ink, lw, seed=seed + 4,
                jitter=0.5)
    ink_poly(fr, [(hx + f * 10 * s, hy - 4 * s), (hx + f * 26 * s, hy + 1 * s),
                  (hx + f * 10 * s, hy + 6 * s)],
             shade(pal["warm"], 0.9), ink, max(1, lw - 1), seed=seed + 5, jitter=0.4)
    ink_line(fr, [(hx + f * 10 * s, hy + 1 * s), (hx + f * 25 * s, hy + 1 * s)],
             shade(body, 0.6), 1, seed=seed + 55)
    ink_ellipse(fr, hx + f * 5 * s, hy - 3 * s, 2.8 * s, 2.8 * s, ink, None, 0,
                seed=seed + 6)
    if perched:
        for k in (-1, 1):
            ink_line(fr, [(bx + k * 4 * s, by + 15 * s), (bx + k * 3 * s, y)],
                     shade(pal["warm"], 0.65), max(1, lw - 1), seed=seed + 7 + k)
            ink_line(fr, [(bx + k * 3 * s, y), (bx + f * 8 * s, y + 1 * s)],
                     shade(pal["warm"], 0.65), max(1, lw - 1), seed=seed + 9 + k)


# ------------------------------------------------------------------ goat

def goat(fr, pal, x, y, s=1.0, facing=1, lying=False, head=0.0, legs=(0.0, 0.0),
         young=False, body=(206, 198, 182), seed=1, scar=False):
    """A goat in silhouette, not a slab with sticks.

    Deep chest, narrow flank, a sloping back, a wedge head with a Roman nose,
    ridged horns swept back, an ear that moves, a beard, cloven hooves, and
    legs with the knee forward and the hock behind. Head sits to the left;
    pass facing=-1 to flip the animal.
    """
    ink = pal["ink"]
    lw = max(1, int(fr.s(max(2.0, 3.0 * s))))
    f = facing
    hide = shade(body, 0.99)

    def P(px, py):
        return (x + px * s * f, y + py * s)

    if lying:
        shadow(fr, x, y + 6 * s, 92 * s, 15 * s, strength=65)
    else:
        shadow(fr, x, y + 2 * s, 86 * s, 14 * s, strength=70)

    base = -58 if lying else -108

    # legs first, so the barrel covers their tops
    if not lying:
        for i, (px, kind) in enumerate(((-46, "front"), (-30, "front"),
                                        (44, "back"), (64, "back"))):
            swing = legs[i % 2] * 12 * s
            top = P(px, base + 12)
            if kind == "front":
                knee = P(px - 6, base + 54)
                hoof = P(px - 2 + swing / s, -6)
            else:
                knee = P(px + 8, base + 50)
                hoof = P(px + 4 + swing / s, -6)
            limb(fr, [top, knee, hoof], [25 * s, 15 * s, 10 * s], shade(body, 0.93),
                 ink, lw, seed=seed + i)
            # cloven hoof
            hx, hy = hoof
            ink_poly(fr, [(hx - 10 * s, hy), (hx + 10 * s, hy),
                          (hx + 9 * s, hy - 12 * s), (hx - 9 * s, hy - 12 * s)],
                     shade(pal["ground"], 0.4), ink, max(1, lw - 1), seed=seed + 20 + i)
            ink_line(fr, [(hx, hy - 12 * s), (hx, hy)], ink, max(1, lw - 1),
                     seed=seed + 30 + i)
    else:
        # folded legs under the body: hooves on the ground, knees tucked
        for i, px in enumerate((-40, -14, 34, 58)):
            knee = P(px + 10, base + 24)
            hoof = P(px + 26, -8)
            limb(fr, [P(px, base + 6), knee, hoof], [23 * s, 14 * s, 9 * s],
                 shade(body, 0.93), ink, lw, seed=seed + i)
            hx, hy = hoof
            ink_poly(fr, [(hx - 7 * s, hy), (hx + 7 * s, hy),
                          (hx + 6 * s, hy - 8 * s), (hx - 6 * s, hy - 8 * s)],
                     shade(pal["ground"], 0.4), ink, max(1, lw - 1), seed=seed + 40 + i)

    # barrel: deep chest, narrow flank, sloping back
    barrel = [P(-70, base - 34), P(-58, base - 52), P(-14, base - 56),
              P(34, base - 50), P(66, base - 36), P(72, base - 14),
              P(40, base + 6), P(-18, base + 8), P(-56, base + 2),
              P(-68, base - 12)]
    ink_poly(fr, barrel, hide, ink, lw, seed=seed + 1)
    # belly line and rib shadow
    ink_line(fr, [P(-52, base + 2), P(-6, base + 8), P(42, base + 4)],
             shade(body, 0.8), max(1, lw - 1), seed=seed + 2)
    # short tail, lifted
    ink_poly(fr, [P(68, base - 30), P(80, base - 46), P(84, base - 28), P(74, base - 18)],
             shade(body, 0.95), ink, lw, seed=seed + 3)

    # neck: a real taper from the withers to the jaw
    n0 = P(-56, base - 44)
    n1 = P(-76, base - 66 + head * 7)
    hx, hy = P(-88, base - 78 + head * 10)
    limb(fr, [n0, n1, (hx + 8 * s, hy + 10 * s)], [46 * s, 36 * s, 30 * s], hide, ink,
         lw, seed=seed + 4)

    # skull, then the wedge muzzle with a Roman nose
    ink_ellipse(fr, hx, hy, 20 * s, 17 * s, shade(body, 1.04), ink, lw,
                seed=seed + 5, jitter=0.6)
    muzzle = [(hx - 10 * s, hy - 8 * s), (hx - 34 * s, hy - 2 * s),
              (hx - 40 * s, hy + 8 * s), (hx - 30 * s, hy + 16 * s),
              (hx - 6 * s, hy + 16 * s)]
    ink_poly(fr, muzzle, shade(body, 1.07), ink, lw, seed=seed + 6, jitter=0.5)
    ink_line(fr, [(hx - 34 * s, hy + 4 * s), (hx - 6 * s, hy + 12 * s)],
             shade(body, 0.74), max(1, lw - 1), seed=seed + 7)
    ink_ellipse(fr, hx - 34 * s, hy + 6 * s, 2.4 * s, 2.0 * s, ink, None, 0, seed=seed + 8)
    # horn: a solid crescent, ridged
    if young:
        ink_ellipse(fr, hx - 2 * s, hy - 16 * s, 5 * s, 6 * s,
                    shade(pal["ground"], 0.55), ink, max(1, lw - 1), seed=seed + 9)
    else:
        horn = [(hx + 6 * s, hy - 14 * s), (hx - 4 * s, hy - 34 * s),
                (hx - 22 * s, hy - 46 * s), (hx - 28 * s, hy - 40 * s),
                (hx - 12 * s, hy - 28 * s), (hx - 4 * s, hy - 12 * s)]
        ink_poly(fr, horn, shade(pal["ground"], 0.5), ink, lw, seed=seed + 9)
        for k in range(4):
            ink_line(fr, [(hx - k * 6 * s, hy - 16 * s - k * 6 * s),
                          (hx + 5 * s - k * 6 * s, hy - 14 * s - k * 6 * s)],
                     shade(pal["ground"], 0.3), 1, seed=seed + 50 + k)
    # ear behind the skull, eye, beard
    ink_poly(fr, [(hx + 6 * s, hy - 12 * s), (hx + 26 * s, hy - 16 * s + head * 3 * s),
                  (hx + 10 * s, hy - 2 * s)],
             shade(body, 0.9), ink, max(1, lw - 1), seed=seed + 10)
    ink_ellipse(fr, hx - 4 * s, hy - 2 * s, 3.6 * s, 3.4 * s, ink, None, 0, seed=seed + 11)
    ink_poly(fr, [(hx - 24 * s, hy + 16 * s), (hx - 18 * s, hy + 32 * s),
                  (hx - 30 * s, hy + 28 * s)],
             shade(body, 0.86), ink, max(1, lw - 1), seed=seed + 12)
    if scar:
        ink_line(fr, [(hx - 12 * s, hy - 12 * s), (hx + 6 * s, hy - 16 * s)],
                 mix(pal["ink"], (255, 255, 255), 0.55), max(2, lw), seed=seed + 13)
        ink_line(fr, [(hx - 10 * s, hy - 7 * s), (hx + 8 * s, hy - 11 * s)],
                 shade(body, 0.6), max(1, lw - 1), seed=seed + 14)


# ------------------------------------------------------------------ cat

def cat(fr, pal, x, y, s=1.0, facing=1, tail=0.0, head=0.0, stalk=False,
        body=(78, 72, 74), seed=1, sit=False):
    """A cat that reads at a glance: low body, ears, a tail that curls, paws with toes."""
    ink = pal["ink"]
    lw = max(1, int(fr.s(max(1.8, 2.8 * s))))
    f = facing
    body_y = y - (44 if not sit else 60) * s
    shadow(fr, x, y + 2 * s, 62 * s, 13 * s, strength=70)

    def P(px, py):
        return (x + px * s * f, y + py * s)

    # tail: thick at the base, curling up
    tail_pts = [(x - 56 * s * f, body_y + 4 * s),
                (x - 84 * s * f, body_y - 26 * s - 10 * tail * s),
                (x - 72 * s * f, body_y - 58 * s - 18 * tail * s),
                (x - 58 * s * f, body_y - 72 * s - 22 * tail * s)]
    limb(fr, tail_pts, [12 * s, 9 * s, 7 * s, 5 * s], body, ink, lw, seed=seed + 1)

    # legs with a joint, then paws with toes
    for i, px in enumerate((-40, -22, 24, 40)):
        top = (x + px * s * f, body_y + (18 if not stalk else 14) * s)
        mid = (x + (px + 4) * s * f, y - 20 * s)
        paw = (x + (px + 7) * s * f, y - 6 * s)
        limb(fr, [top, mid, paw], [14 * s, 10 * s, 8 * s], shade(body, 0.96), ink, lw,
             seed=seed + 2 + i)
        hx, hy = paw
        ink_ellipse(fr, hx, hy + 2 * s, 11 * s, 6 * s, shade(body, 1.06), ink,
                    max(1, lw - 1), seed=seed + 10 + i)
        for k in range(3):
            ink_line(fr, [(hx - 5 * s + k * 5 * s, hy + 5 * s),
                          (hx - 5 * s + k * 5 * s, hy - 1 * s)],
                     shade(body, 0.62), 1, seed=seed + 20 + i * 3 + k)

    # body: low and long when stalking
    bl = 64 if not stalk else 76
    bh = (30 if not stalk else 23)
    ink_ellipse(fr, x, body_y, bl * s, bh * s, body, ink, lw, seed=seed + 14, jitter=0.8)
    ink_line(fr, [P(-30, body_y - y - 12), P(10, body_y - y - 16)],
             shade(body, 0.72), max(1, lw - 1), seed=seed + 15)

    # head: cheeks, muzzle, ears
    hx = x + f * (bl - 10) * s
    hy = body_y - (18 if not stalk else 8) * s - 10 * head * s
    ink_ellipse(fr, hx, hy, 25 * s, 22 * s, shade(body, 1.06), ink, lw, seed=seed + 16,
                jitter=0.6)
    ink_poly(fr, [(hx + f * 8 * s, hy + 6 * s), (hx + f * 24 * s, hy + 10 * s),
                  (hx + f * 8 * s, hy + 18 * s)],
             shade(body, 1.12), ink, max(1, lw - 1), seed=seed + 17)
    for e in (-1, 1):
        ink_poly(fr, [(hx + e * 7 * s, hy - 16 * s), (hx + e * 15 * s, hy - 36 * s),
                      (hx + e * 21 * s, hy - 14 * s)],
                 shade(body, 1.0), ink, max(1, lw - 1), seed=seed + 18 + e)
    ink_ellipse(fr, hx + f * 9 * s, hy - 2 * s, 3.4 * s, 4.0 * s, ink, None, 0,
                seed=seed + 20)
    ink_ellipse(fr, hx + f * 18 * s, hy + 8 * s, 2.6 * s, 2.2 * s,
                shade(pal["warm"], 0.85), ink, 1, seed=seed + 21)
    # whiskers
    for k in (-1, 1):
        ink_line(fr, [(hx + f * 16 * s, hy + 10 * s + k * 3 * s),
                      (hx + f * 36 * s, hy + 8 * s + k * 7 * s)],
                 mix(ink, body, 0.4), 1, seed=seed + 30 + k)
    # collar with the bell
    ink_line(fr, [(hx - 12 * s, hy + 16 * s), (hx + 8 * s, hy + 21 * s)], ink, lw,
             seed=seed + 22)
    ink_ellipse(fr, hx - 3 * s, hy + 26 * s, 5.5 * s, 5.5 * s,
                shade(pal["warm"], 0.9), ink, max(1, lw - 1), seed=seed + 23)
