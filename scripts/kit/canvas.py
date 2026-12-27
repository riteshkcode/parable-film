"""canvas.py - the drawing surface, the camera, the look.

Everything in a film is drawn in code into a 1080x1920 artboard, then the
camera transform is applied, then the caption layer is drawn on top in screen
space, then the look pass (grain, vignette, bloom) runs over the whole frame.

World coordinates are the artboard: x 0..1080, y 0..1920, floor line at
FLOOR_Y. A camera has a centre (cx, cy) and a zoom; at cx=540, cy=960, z=1
the world fills the frame exactly.
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
FLOOR_Y = 1420          # where the ground meets the set
CAP_BASELINE = 1441     # caption baseline, identical in every beat
CAP_BAND = (1402, 1445)  # the only rows a caption may occupy
CAP_SAFE = 864          # 80% of W: the caption's ink must sit inside this


# ---------------------------------------------------------------- palettes

PALETTES = {
    # warm summer dusk: the default exterior
    "dusk_warm": dict(
        sky_top=(122, 96, 132), sky_low=(226, 150, 118),
        sun=(255, 206, 150), hill_far=(150, 128, 146), hill_mid=(104, 92, 110),
        hill_near=(72, 64, 78), ground=(96, 76, 66), ground_lit=(150, 112, 84),
        ink=(242, 230, 208), warm=(255, 196, 128), night=False,
    ),
    "dawn_pale": dict(
        sky_top=(196, 206, 220), sky_low=(244, 226, 206),
        sun=(255, 238, 208), hill_far=(186, 196, 202), hill_mid=(150, 162, 168),
        hill_near=(112, 122, 126), ground=(92, 80, 68), ground_lit=(140, 120, 96),
        ink=(246, 238, 222), warm=(255, 224, 170), night=False,
    ),
    "night_blue": dict(
        sky_top=(22, 30, 56), sky_low=(46, 62, 96),
        sun=(206, 222, 255), hill_far=(40, 50, 78), hill_mid=(30, 38, 60),
        hill_near=(20, 26, 42), ground=(26, 32, 48), ground_lit=(46, 56, 78),
        ink=(226, 232, 244), warm=(170, 200, 255), night=True,
    ),
    "grey_flat": dict(
        sky_top=(150, 150, 148), sky_low=(186, 184, 178),
        sun=(214, 212, 204), hill_far=(158, 158, 154), hill_mid=(132, 132, 128),
        hill_near=(104, 104, 100), ground=(104, 100, 92), ground_lit=(132, 126, 114),
        ink=(236, 232, 222), warm=(212, 204, 186), night=False,
    ),
    "winter_white": dict(
        sky_top=(196, 204, 212), sky_low=(224, 228, 230),
        sun=(238, 240, 240), hill_far=(206, 212, 214), hill_mid=(184, 192, 194),
        hill_near=(158, 166, 168), ground=(226, 228, 226), ground_lit=(244, 246, 244),
        ink=(70, 72, 74), warm=(255, 250, 236), night=False,
    ),
    "interior_warm": dict(
        sky_top=(78, 58, 52), sky_low=(120, 90, 74),
        sun=(255, 206, 150), hill_far=(96, 74, 66), hill_mid=(84, 64, 58),
        hill_near=(72, 54, 50), ground=(104, 78, 64), ground_lit=(146, 108, 82),
        ink=(240, 226, 204), warm=(255, 198, 132), night=True,
    ),
    "sodium_night": dict(
        sky_top=(30, 34, 40), sky_low=(64, 62, 52),
        sun=(255, 196, 120), hill_far=(48, 52, 50), hill_mid=(38, 42, 42),
        hill_near=(28, 32, 32), ground=(44, 46, 42), ground_lit=(92, 82, 56),
        ink=(232, 226, 210), warm=(255, 190, 110), night=True,
    ),
}


def palette(name):
    return dict(PALETTES[name])


# ---------------------------------------------------------------- easing

def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def ease(t):
    """Smoothstep: every move eases in and out. Nothing snaps."""
    t = clamp(t)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(round(lerp(a, b, t))) for a, b in zip(c1, c2))


def shade(c, f):
    return tuple(max(0, min(255, int(round(v * f)))) for v in c)


# ---------------------------------------------------------------- camera

class Camera:
    """A camera keyed on time: keys are (t, cx, cy, zoom).

    Between keys the camera eases, so it drifts and floats instead of
    snapping. The camera moves the artwork only; captions are drawn after it.
    """

    def __init__(self, keys, t0=0.0):
        self.keys = sorted(keys, key=lambda k: k[0])
        self.t0 = t0

    def at(self, t):
        keys = self.keys
        if not keys:
            return 540.0, 960.0, 1.0
        if t <= keys[0][0]:
            return keys[0][1], keys[0][2], keys[0][3]
        if t >= keys[-1][0]:
            return keys[-1][1], keys[-1][2], keys[-1][3]
        for i in range(len(keys) - 1):
            a, b = keys[i], keys[i + 1]
            if a[0] <= t <= b[0]:
                span = (b[0] - a[0]) or 1e-6
                k = ease((t - a[0]) / span)
                return (lerp(a[1], b[1], k), lerp(a[2], b[2], k), lerp(a[3], b[3], k))
        return keys[-1][1], keys[-1][2], keys[-1][3]

    def project(self, t, x, y):
        cx, cy, z = self.at(t)
        return ((x - cx) * z + W / 2.0, (y - cy) * z + H / 2.0)


def camera_cy(zoom, floor_screen=1380.0):
    """The camera height that puts the floor line at floor_screen.

    Every beat is composed so the ground line lands at about 72% of the frame
    and the caption band sits on the near ground, not on the set.
    """
    return FLOOR_Y - (floor_screen - H / 2.0) / zoom


class Frame:
    """One frame: a drawing surface plus the camera that owns it."""

    def __init__(self, cam_at):
        self.img = Image.new("RGB", (W, H), (0, 0, 0))
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.cam_at = cam_at      # (cx, cy, zoom) for this frame
        self.emissive = Image.new("RGB", (W, H), (0, 0, 0))
        self.ed = ImageDraw.Draw(self.emissive, "RGBA")

    # world -> screen
    def p(self, x, y):
        cx, cy, z = self.cam_at
        return ((x - cx) * z + W / 2.0, (y - cy) * z + H / 2.0)

    def s(self, v):
        return v * self.cam_at[2]

    def band_top_world(self):
        """The world y that lands on the top of the caption band.

        Compose with this: anything that carries meaning must sit above it, so
        the caption falls on the near ground and never on an object.
        """
        cx, cy, z = self.cam_at
        return cy + (CAP_BAND[0] - H / 2.0) / z

    def floor_screen(self):
        cx, cy, z = self.cam_at
        return (FLOOR_Y - cy) * z + H / 2.0

    def pts(self, seq):
        return [self.p(x, y) for x, y in seq]


# ---------------------------------------------------------------- ink shapes

def _jitter(pts, seed, amount=1.1):
    rng = random.Random(seed)
    return [(x + rng.uniform(-amount, amount), y + rng.uniform(-amount, amount))
            for x, y in pts]


def ink_poly(fr, pts, fill, ink=None, width=3, seed=1, alpha=255, jitter=1.1):
    """A filled shape with a hand-inked contour.

    The fill is inset slightly so it does not quite meet the line, and the
    line wobbles: that is what makes a code-drawn shape read as drawn.
    """
    ink = ink or (240, 230, 210)
    sp = _jitter(fr.pts(pts), seed, jitter)
    if fill is not None:
        fr.d.polygon(sp, fill=fill + (alpha,) if len(fill) == 3 else fill)
    if width > 0:
        fr.d.line(sp + [sp[0]], fill=ink + (alpha,), width=max(1, int(width)),
                  joint="curve")


def ink_line(fr, pts, ink, width=3, seed=1, alpha=255, jitter=1.0):
    sp = _jitter(fr.pts(pts), seed, jitter)
    fr.d.line(sp, fill=ink + (alpha,), width=max(1, int(width)), joint="curve")
    return sp


def ink_ellipse(fr, cx, cy, rx, ry, fill=None, ink=None, width=3, seed=1,
                alpha=255, jitter=1.0):
    ink = ink or (240, 230, 210)
    rng = random.Random(seed)
    pts = []
    n = 26
    for i in range(n):
        a = 2 * math.pi * i / n
        jx = rng.uniform(-jitter, jitter)
        jy = rng.uniform(-jitter, jitter)
        pts.append((cx + (rx + jx) * math.cos(a), cy + (ry + jy) * math.sin(a)))
    sp = fr.pts(pts)
    if fill is not None:
        fr.d.polygon(sp, fill=fill + (alpha,) if len(fill) == 3 else fill)
    if width > 0:
        fr.d.line(sp + [sp[0]], fill=ink + (alpha,), width=max(1, int(width)),
                  joint="curve")


def limb(fr, pts, widths, fill, ink=None, width=3, seed=1, alpha=255):
    """A tapered limb along a joint chain: arms, legs, necks, tails, branches.

    pts are the joints in world space, widths the thickness at each joint.
    Building limbs this way is what stops a figure reading as a stick.
    """
    ink = ink or (240, 230, 210)
    sp = fr.pts(pts)
    sw = [max(1.0, fr.s(w)) for w in widths]
    left, right = [], []
    for i in range(len(sp) - 1):
        x0, y0 = sp[i]
        x1, y1 = sp[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-6
        nx, ny = -dy / L, dx / L
        w0, w1 = sw[i] / 2.0, sw[i + 1] / 2.0
        left.append((x0 + nx * w0, y0 + ny * w0))
        left.append((x1 + nx * w1, y1 + ny * w1))
        right.append((x0 - nx * w0, y0 - ny * w0))
        right.append((x1 - nx * w1, y1 - ny * w1))
    poly = left + list(reversed(right))
    if fill is not None:
        fr.d.polygon(poly, fill=fill + (alpha,) if len(fill) == 3 else fill)
    if width > 0:
        fr.d.line(left, fill=ink + (alpha,), width=max(1, int(width)), joint="curve")
        fr.d.line(right, fill=ink + (alpha,), width=max(1, int(width)), joint="curve")
    return poly


def shadow(fr, x, y, rx, ry, strength=90, colour=(18, 14, 16)):
    """A soft contact shadow: every figure stands in its ground, not on it."""
    cx, cy = fr.p(x, y)
    rx, ry = fr.s(rx), fr.s(ry)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=colour + (strength,))
    layer = layer.filter(ImageFilter.GaussianBlur(max(2, int(fr.s(9)))))
    fr.img.paste(layer, (0, 0), layer)
    fr.d = ImageDraw.Draw(fr.img, "RGBA")


def glow(fr, x, y, r, colour, strength=160):
    """Emissive light: drawn on the emissive layer so bloom can find it."""
    cx, cy = fr.p(x, y)
    r = fr.s(r)
    fr.ed.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour + (strength,))
    fr.d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55],
                 fill=colour + (min(255, strength + 60),))


# ---------------------------------------------------------------- the set

_GRAD_CACHE = {}


def vgrad(top, low, y0, y1, power=0.85):
    """A cached full-height gradient, cropped: the sky and ground fills."""
    key = (tuple(top), tuple(low), power)
    img = _GRAD_CACHE.get(key)
    if img is None:
        k = (np.arange(H, dtype=np.float32) / max(1.0, H - 1)) ** power
        a = np.array(top, dtype=np.float32)
        b = np.array(low, dtype=np.float32)
        strip = (a[None, :] * (1 - k[:, None]) + b[None, :] * k[:, None])
        strip = np.repeat(strip[:, None, :], W, axis=1)
        img = Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8))
        _GRAD_CACHE[key] = img
    return img.crop((0, int(y0), W, int(y1)))


def sky(fr, pal, t=0.0, clouds=3, stars=0):
    """Vertical gradient with drifting cloud banks and a low sun."""
    top, low = pal["sky_top"], pal["sky_low"]
    fr.img.paste(vgrad(top, low, 0, H), (0, 0))
    if stars:
        rng = random.Random(7)
        for _ in range(stars):
            x, y = rng.uniform(0, W), rng.uniform(0, H * 0.45)
            r = rng.uniform(1, 2.2)
            fr.d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 236, 250, 200))
    if clouds:
        rng = random.Random(11)
        for i in range(clouds):
            base_y = 240 + i * 120
            cx = (rng.uniform(-200, W + 200) + t * (7 + i * 4)) % (W + 500) - 250
            cw = rng.uniform(260, 420)
            ch = rng.uniform(26, 46)
            col = mix(pal["sky_low"], pal["sun"], 0.25 + 0.1 * i)
            for j in range(3):
                fr.d.ellipse([cx - cw / 2 + j * cw * 0.22, base_y + j * 12,
                              cx + cw / 2 + j * cw * 0.22, base_y + ch + j * 12],
                             fill=col + (46,))


def _ridge(seed, amp, base, roughness=0.55, n=9):
    rng = random.Random(seed)
    pts = [(0.0, base)]
    xs = [i / n for i in range(n + 1)]
    ys = [rng.uniform(-1, 1) for _ in range(n + 1)]
    for i, x in enumerate(xs):
        # blend neighbours so the ridge is jagged but continuous
        v = ys[i] * 0.6 + ys[max(0, i - 1)] * 0.2 + ys[min(n, i + 1)] * 0.2
        pts.append((x * W, base - v * amp - (roughness * amp * 0.15)))
    pts.append((W, base))
    return pts


def hills(fr, pal, layers=3, t=0.0, horizon=1180):
    """Layered parallax ridges: distance instead of a flat band of humps."""
    cols = [pal["hill_far"], pal["hill_mid"], pal["hill_near"]]
    for i in range(layers):
        depth = i / max(1, layers - 1)
        base = horizon - 60 + i * 70
        pts = _ridge(101 + i, 150 - 34 * i, base)
        drift = (t * (2 + i * 3)) % 40
        pts = [(x + drift, y) for x, y in pts]
        col = cols[min(i, len(cols) - 1)]
        if i == 0:
            col = mix(col, pal["sky_low"], 0.35)
        ink = mix(col, pal["ink"], 0.18)
        ink_poly(fr, pts, col, ink, width=0, seed=200 + i)


def ground(fr, pal, t=0.0, tufts=72, stones=20, lit=True, path=True):
    """The ground is a drawn surface, never a flat slab.

    Warm dirt with a lit strip where the light catches it, instanced grass at
    three depths, stones, a path running out of frame, and a foreground band
    of closer growth so the bottom edge reads as ground under the camera.
    """
    fy = FLOOR_Y
    y_top = int(max(0, min(H - 1, fr.p(0, fy)[1])))
    strip = vgrad(pal["ground_lit"], shade(pal["ground"], 0.82), y_top, H, power=0.8)
    fr.img.paste(strip, (0, y_top))
    # The near ground sits in its own shade. This is what makes the caption
    # band legible on a pale set without touching the caption: no panel, no
    # scrim behind the text, just the ground's own tone falling away.
    top = FLOOR_Y - 260
    ys = np.arange(H, dtype=np.float32)
    k = np.clip((ys - top) / 250.0, 0.0, 1.0) ** 0.55
    alpha = (k * 0.66)[:, None]
    ba = np.zeros((H, W, 4), dtype=np.uint8)
    ba[:, :, 0:3] = (12, 9, 11)
    ba[:, :, 3] = np.repeat((alpha * 255).astype(np.uint8), W, axis=1)
    band = Image.fromarray(ba)
    fr.img.paste(band, (0, 0), band)

    if lit:
        # a warm strip where the low sun catches the ground
        gy = fr.p(0, fy + 26)[1]
        fr.d.rectangle([0, gy - fr.s(10), W, gy + fr.s(40)], fill=pal["warm"] + (26,))
        gx, gy2 = fr.p(540, fy + 150)
        fr.d.ellipse([gx - 640, gy2 - 210, gx + 640, gy2 + 230],
                     fill=pal["ground_lit"] + (70,))

    if path:
        # a dirt path: two edges converging, so the floor has depth
        pth = [(W * 0.44, fy + 62), (W * 0.58, fy + 62), (W * 0.90, H), (W * 0.12, H)]
        ink_poly(fr, pth, mix(pal["ground_lit"], pal["ink"], 0.12), None, 0, seed=70)
        for edge in ([(W * 0.44, fy + 62), (W * 0.12, H)],
                     [(W * 0.58, fy + 62), (W * 0.90, H)]):
            ink_line(fr, edge, mix(pal["ground_lit"], pal["ink"], 0.45),
                     max(1, int(fr.s(2.2))), seed=71)

    rng = random.Random(31)
    for _ in range(stones):
        x = rng.uniform(0, W)
        y = rng.uniform(fy + 10, 1915)
        depth = clamp((y - fy) / (H - fy))
        sx, sy = fr.p(x, y)
        r = fr.s(rng.uniform(3, 9) * (0.5 + depth))
        fr.d.ellipse([sx - r, sy - r * 0.5, sx + r, sy + r * 0.5],
                     fill=mix(pal["ground"], pal["ink"], 0.18) + (170,))
        fr.d.arc([sx - r, sy - r * 0.5, sx + r, sy + r * 0.5], 200, 340,
                 fill=mix(pal["ink"], pal["ground"], 0.55) + (140,),
                 width=max(1, int(fr.s(1.6))))

    for _ in range(tufts):
        x = rng.uniform(-10, W + 10)
        y = rng.uniform(fy + 4, 1930)
        depth = clamp((y - fy) / (H - fy))
        sx, sy = fr.p(x, y)
        h = fr.s(rng.uniform(10, 20) * (0.55 + 1.5 * depth))
        sway = math.sin(t * 1.6 + x * 0.01) * fr.s(2 + 4 * depth)
        col = mix(pal["ground_lit"], pal["ink"], rng.uniform(0.05, 0.5))
        for k in range(3):
            fr.d.line([(sx + k * fr.s(3) - fr.s(4), sy),
                       (sx + k * fr.s(3) - fr.s(4) + sway, sy - h)],
                      fill=col + (215,), width=max(1, int(fr.s(2.0 + 1.2 * depth))))

    # foreground growth at the bottom edge: closer than the subject, so the
    # frame bottom is ground the camera is standing on
    for i in range(9):
        x = (i * 137 + 40) % W
        y = 1935
        sx, sy = fr.p(x, y)
        h = fr.s(rng.uniform(60, 110))
        col = shade(pal["ground"], 0.72)
        for k in range(5):
            fr.d.line([(sx + k * fr.s(7) - fr.s(14), sy),
                       (sx + k * fr.s(7) - fr.s(14) + math.sin(t * 1.2 + i) * fr.s(6),
                        sy - h * rng.uniform(0.6, 1.0))],
                      fill=col + (235,), width=max(1, int(fr.s(3.4))))


def tree(fr, pal, x, y, s=1.0, t=0.0, blossom=True, seed=5):
    """Trunk, branches, clustered foliage with gaps: never one flat blob."""
    sway = math.sin(t * 1.1 + seed) * 4 * s
    trunk = [(x, y), (x + 6 * s + sway, y - 150 * s), (x + 16 * s + sway, y - 300 * s)]
    limb(fr, trunk, [34 * s, 24 * s, 14 * s], shade(pal["ground"], 0.7),
         mix(pal["ink"], pal["ground"], 0.4), width=int(fr.s(3)), seed=seed)
    rng = random.Random(seed)
    for i in range(5):
        ang = -1.9 + i * 0.45 + rng.uniform(-0.1, 0.1)
        bx, by = x + 16 * s + sway, y - 300 * s
        ex, ey = bx + math.cos(ang) * 120 * s, by + math.sin(ang) * 90 * s
        limb(fr, [(bx, by), ((bx + ex) / 2, (by + ey) / 2 - 20 * s), (ex, ey)],
             [12 * s, 8 * s, 5 * s], shade(pal["ground"], 0.7),
             mix(pal["ink"], pal["ground"], 0.4), width=int(fr.s(2)), seed=seed + i)
    # foliage: many small clusters with sky showing through
    col = (216, 148, 168) if blossom else mix(pal["hill_near"], (90, 140, 90), 0.6)
    for i in range(26):
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(20, 150) * s
        cx = x + 16 * s + math.cos(ang) * rad + sway
        cy = y - 330 * s + math.sin(ang) * rad * 0.62
        r = rng.uniform(26, 62) * s
        ink_ellipse(fr, cx, cy, r, r * 0.8, mix(col, pal["ink"], rng.uniform(0.0, 0.35)),
                    mix(col, pal["ink"], 0.55), width=int(fr.s(2.2)),
                    seed=seed * 31 + i, jitter=1.6)


def house(fr, pal, x, y, s=1.0, windows=2, lit=1.0, t=0.0, door=True):
    """A wall, a roof of individual tiles, a lit window, a door: reads as a place."""
    w, h = 260 * s, 190 * s
    wall = mix(pal["ground_lit"], pal["ground"], 0.42)
    roof = shade(pal["ground"], 0.55)
    ink = mix(pal["ink"], pal["ground"], 0.35)
    ink_poly(fr, [(x - w / 2, y), (x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y)],
             wall, ink, width=int(fr.s(2.6)), seed=3)
    # roof: a slab of individual tiles, with an overhang
    ink_poly(fr, [(x - w / 2 - 24 * s, y - h), (x - w / 2 + 14 * s, y - h - 78 * s),
                  (x + w / 2 - 14 * s, y - h - 78 * s), (x + w / 2 + 24 * s, y - h)],
             roof, ink, width=int(fr.s(2.8)), seed=4)
    for i in range(9):
        tx = x - w / 2 - 18 * s + i * (w + 36 * s) / 9
        fr.d.line([fr.p(tx, y - h - 6 * s), fr.p(tx + 3 * s, y - h - 70 * s)],
                  fill=mix(pal["ink"], roof, 0.55) + (150,),
                  width=max(1, int(fr.s(1.5))))
    if door:
        dw, dh = 40 * s, 74 * s
        ink_poly(fr, [(x - dw / 2, y), (x - dw / 2, y - dh), (x + dw / 2, y - dh),
                      (x + dw / 2, y)], shade(wall, 0.62), ink,
                 width=int(fr.s(2)), seed=30)
        fr.d.ellipse([*fr.p(x + dw * 0.3, y - dh * 0.5),
                      *fr.p(x + dw * 0.42, y - dh * 0.42)],
                     fill=mix(pal["warm"], pal["ink"], 0.4) + (230,))
    for i in range(windows):
        wx = x - w / 4 + i * (w / 2)
        ww, wh = 48 * s, 56 * s
        wy = y - h * 0.62
        ink_poly(fr, [(wx - ww / 2, wy), (wx - ww / 2, wy - wh),
                      (wx + ww / 2, wy - wh), (wx + ww / 2, wy)],
                 mix(pal["warm"], (255, 255, 255), 0.22) if lit > 0 else shade(wall, 0.5),
                 ink, width=int(fr.s(2.2)), seed=10 + i)
        if lit > 0:
            glow(fr, wx, wy - wh / 2, ww * 0.85, pal["warm"], int(120 * lit))
        fr.d.line([fr.p(wx, wy), fr.p(wx, wy - wh)],
                  fill=mix(wall, ink, 0.45) + (170,), width=max(1, int(fr.s(1.8))))
        fr.d.line([fr.p(wx - ww / 2, wy - wh / 2), fr.p(wx + ww / 2, wy - wh / 2)],
                  fill=mix(wall, ink, 0.45) + (170,), width=max(1, int(fr.s(1.8))))
    # chimney
    ink_poly(fr, [(x + w * 0.26, y - h - 60 * s), (x + w * 0.26, y - h - 118 * s),
                  (x + w * 0.36, y - h - 118 * s), (x + w * 0.36, y - h - 60 * s)],
             shade(roof, 0.9), ink, width=int(fr.s(2.2)), seed=33)


def fence(fr, pal, x0, x1, y, h=150, rails=3, posts=None, seed=8, gap=None):
    """A fence line with posts and rails. gap=(xa, xb) leaves an opening."""
    ink = mix(pal["ink"], pal["ground"], 0.35)
    wood = shade(pal["ground"], 0.86)
    posts = posts or int((x1 - x0) / 120)
    for i in range(posts + 1):
        px = x0 + i * (x1 - x0) / max(1, posts)
        if gap and gap[0] < px < gap[1]:
            continue
        ink_poly(fr, [(px - 7, y), (px - 7, y - h), (px + 7, y - h), (px + 7, y)],
                 wood, ink, width=int(fr.s(2.4)), seed=seed + i)
    for r in range(rails):
        ry = y - h * (0.28 + 0.34 * r)
        segs = [(x0, x1)]
        if gap:
            segs = [(x0, gap[0]), (gap[1], x1)]
        for a, b in segs:
            if b - a < 20:
                continue
            ink_poly(fr, [(a, ry - 7), (a, ry + 7), (b, ry + 7), (b, ry - 7)],
                     wood, ink, width=int(fr.s(2.2)), seed=seed + 40 + r)
    # the fence throws its own shadow
    shadow(fr, (x0 + x1) / 2, y + 8, (x1 - x0) / 2, 22, strength=54)


def gate(fr, pal, x0, x1, y, h=320, open_angle=0.0, seed=12, light=None):
    """A barred gate: you can see the hill through it, which is the point."""
    ink = mix(pal["ink"], pal["ground"], 0.3)
    wood = shade(pal["ground"], 0.8)
    x1a = x0 + (x1 - x0) * math.cos(open_angle)
    for i in range(6):
        gx = lerp(x0, x1a, i / 5.0)
        ink_poly(fr, [(gx - 5, y), (gx - 5, y - h), (gx + 5, y - h), (gx + 5, y)],
                 wood, ink, width=int(fr.s(2.2)), seed=seed + i)
    for r in range(3):
        ry = y - h * (0.25 + 0.3 * r)
        ink_poly(fr, [(x0, ry - 6), (x0, ry + 6), (x1a, ry + 6), (x1a, ry - 6)],
                 wood, ink, width=int(fr.s(2.2)), seed=seed + 20 + r)
    if light:
        # light coming through the opening: soft, clipped to the gap, never a card
        gx, gy = fr.p((x0 + x1a) / 2, y - h * 0.5)
        rx, ry = fr.s((x1a - x0) * 0.55), fr.s(h * 0.6)
        fr.d.ellipse([gx - rx, gy - ry, gx + rx, gy + ry], fill=light + (70,))


def hillside(fr, pal, y, w=1080):
    """A green hill beyond the gate: the thing worth walking to."""
    green = (104, 138, 92)
    ink_poly(fr, [(0, y), (0, y - 120), (w * 0.35, y - 190), (w * 0.7, y - 150),
                  (w, y - 210), (w, y)], green, mix(green, pal["ink"], 0.25),
             width=0, seed=91)


# ---------------------------------------------------------------- look pass

_VIG = {}
_NOISE = {}


def _vignette(amount):
    key = round(amount, 3)
    v = _VIG.get(key)
    if v is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = (xx - W / 2) / (W / 2)
        dy = (yy - H / 2) / (H / 2)
        r = np.sqrt(dx * dx + dy * dy) / math.sqrt(2)
        v = (1.0 - amount * (r ** 2)).astype(np.float32)
        _VIG[key] = v
    return v


def _noise():
    n = _NOISE.get("n")
    if n is None:
        rng = np.random.default_rng(1234)
        n = rng.normal(0, 0.035, (H + 512, W + 512, 1)).astype(np.float32)
        _NOISE["n"] = n
    return n


def look_pass(img, pal, grain=0.035, vignette=0.35, bloom=0.5, haze=0.0):
    """The shared treatment over the finished frame: bloom, haze, grain, vignette."""
    arr = np.asarray(img, dtype=np.float32)
    v = _vignette(vignette)[..., None]
    if grain:
        n = _noise()
        oy = int(np.random.default_rng().integers(0, n.shape[0] - H))
        ox = int(np.random.default_rng().integers(0, n.shape[1] - W))
        arr *= v * (1.0 + n[oy:oy + H, ox:ox + W, 0][..., None] * (grain / 0.035))
    else:
        arr *= v
    if haze:
        haze_col = np.array(pal["sun"], dtype=np.float32)
        arr = arr * (1 - haze) + haze_col * haze
    np.clip(arr, 0, 255, out=arr)
    return Image.fromarray(arr.astype(np.uint8))


def apply_bloom(img, emissive, amount=0.55):
    """A soft halo around light: blurred at quarter size, which is all a bloom needs."""
    if amount <= 0:
        return img
    small = emissive.resize((W // 4, H // 4), Image.BILINEAR).filter(
        ImageFilter.GaussianBlur(7))
    big = small.resize((W, H), Image.BILINEAR)
    a = np.asarray(img, dtype=np.float32)
    b = np.asarray(big, dtype=np.float32)
    a += b * amount
    np.clip(a, 0, 255, out=a)
    return Image.fromarray(a.astype(np.uint8))
