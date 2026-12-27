"""The goat film's sound bed: one layer per visible action, air that follows the place
(pen night, daylight pen, grey, snow, the diagram, the hall, dawn), music that moves with
it, all ducked under his voice.

This is the file that made the film, shipped as it ran, with only the paths made
portable so it runs from inside this skill:

    python3 assets/sfx/bed09.py

It needs numpy, and synth.py beside it (already there). It reads the dry narration
from ../audio/narr09.wav - the shipped layer is narr09.mp3, so make the wav first:

    ffmpeg -y -i assets/audio/narr09.mp3 assets/audio/narr09.wav

It writes sfx09.wav, music09.wav, mix09.wav and events09.json into assets/sfx/build/.
Everything else in the file is untouched."""
import os, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from synth import *   # noqa

DUR = 165.48
N = n_(DUR)
sfx = np.zeros((N, 2))
music = np.zeros((N, 2))
events = []

def place(buf, x, t, gain=1.0, pan=0.0):
    i = n_(t)
    if i >= N: return
    m = min(len(x), N - i)
    l = np.sqrt(0.5 * (1 - pan)); r = np.sqrt(0.5 * (1 + pan))
    buf[i:i + m, 0] += x[:m] * gain * l
    buf[i:i + m, 1] += x[:m] * gain * r

# ---------------------------------------------------------------- sound makers
def hoof(dur=0.11, amp=1.0):
    return np.concatenate([tick(0.025, 1300) * 0.7, thud(0.10, 155, 78) * 0.55,
                           rustle(0.07, 0.4, 700, 3400) * 0.35]) * amp

def hoofrun(t0, t1, steps, amp=0.5, pan0=-0.4, pan1=0.3, beat=0, what="hooves"):
    for i in range(steps):
        u = i / max(1, steps - 1)
        t = t0 + (t1 - t0) * u
        place(sfx, hoof(0.11, 0.8 + 0.3 * (i % 2)), t, amp * (0.8 + 0.3 * np.sin(i * 2.1)),
              pan0 + (pan1 - pan0) * u)
    events.append((round(t0, 2), beat, what, round(amp, 2)))

def woodhit(amp=1.0):
    x = thud(0.40, 130, 58) * 1.0
    n = len(x); t = np.arange(n) / SR
    nb = bp(noise(0.12), 260, 2800) * 0.55
    x[:len(nb)] += nb
    x = x + 0.30 * np.sin(2 * np.pi * 92 * t) * env(n, 0.004, 0.30, 2.0)
    x = x + 0.18 * np.sin(2 * np.pi * 187 * t) * env(n, 0.004, 0.20, 2.4)
    return x * amp

def gateRattle(amp=1.0):
    n = n_(0.9); x = np.zeros(n)
    for i in range(6):
        c = int(i * 0.11 * SR)
        if c >= n: break
        g = lay(tick(0.05, 900 + i * 130) * 0.7, bp(noise(0.06), 500, 3600) * 0.4) * (1 - i * 0.12)
        w = min(n - c, len(g))
        x[c:c + w] += g[:w]
    return x * amp

def hinge(dur=1.9, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    f = 95 + 55 * t / dur + 22 * np.sin(2 * np.pi * 2.4 * t) + 12 * np.sin(2 * np.pi * 6.1 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.05, dur * 0.7, 1.1)
    x = x * 0.45 + bp(noise(dur), 380, 2600) * 0.30
    x = x * (0.6 + 0.4 * np.sin(2 * np.pi * 3.3 * t))
    return x * amp

def groan(dur=1.4, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    f = 68 + 16 * np.sin(2 * np.pi * 1.7 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.7
    x = x + lp(noise(dur), 320) * 0.5
    return x * env(n, 0.15, dur * 0.6, 1.4) * amp

def bleat(dur=0.7, f0=430, amp=1.0, vib=7.5):
    n = n_(dur); t = np.arange(n) / SR
    f = f0 * (0.86 + 0.14 * np.exp(-t * 5.0)) * (1 + 0.045 * np.sin(2 * np.pi * vib * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros(n)
    for k in range(1, 9):
        x += np.sin(ph * k) / (k ** 0.8)
    x = bp(x, 480, 3400)
    x = x + bp(noise(dur), 900, 4200) * 0.22
    return x * env(n, 0.025, dur * 0.65, 1.5) * amp

def voiceLow(dur=1.6, f0=150, amp=1.0, seed=3):
    n = n_(dur); t = np.arange(n) / SR
    r = np.random.RandomState(seed)
    x = np.zeros(n)
    for k, g in ((1, 1.0), (2, 0.55), (3, 0.35), (4, 0.2)):
        x += g * np.sin(2 * np.pi * f0 * k * t + r.rand() * 6.28)
    x = bp(x, 180, 1600) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 2.6 * t + r.rand())))
    x = x + bp(noise(dur), 400, 3000) * 0.10
    return x * env(n, 0.10, dur * 0.55, 1.3) * amp

def breath(dur=0.9, amp=1.0):
    n = n_(dur)
    return bp(noise(dur), 300, 2600) * env(n, dur * 0.25, dur * 0.6, 1.3) * amp

def lay(*xs):
    n = max(len(x) for x in xs)
    out = np.zeros(n)
    for x in xs:
        out[:len(x)] += x
    return out

def settle(amp=1.0):
    return np.concatenate([rustle(0.30, 0.8, 600, 3600), thud(0.22, 95, 50) * 0.6]) * amp

def step(amp=0.5):
    return np.concatenate([thud(0.16, 78, 40) * 0.7, rustle(0.12, 0.5, 500, 3400) * 0.45]) * amp

def snowHiss(dur, amp=1.0):
    return bp(noise(dur), 2200, 9000) * 0.5 * amp

def ev(t, beat, action, sound, gain=1.0, pan=0.0):
    place(sfx, sound, t, gain, pan)
    events.append((round(t, 2), beat, action, round(gain, 2)))

B = [0.0, 9.00, 25.64, 38.32, 54.44, 64.32, 71.32, 84.88, 105.48, 123.00, 138.56, 155.44, 165.48]

# ---------------------------------------------------------------- the air of each place
amb = np.zeros((N, 2))
# night in the pen, then day, then the grey, then the snow, then the hall, then dawn
place(amb, wind(64.0, 1.0, 400) * 0.55, 0.0, 0.20)
for i, t in enumerate(np.arange(0.7, 104.0, 0.74)):                       # crickets, thinning with the cold
    lvl = 0.014 if t < 25.0 else 0.008 if t < 55.0 else 0.0
    if lvl > 0:
        f = 4100 + (i % 5) * 190
        place(amb, cricket(0.5, f), t, lvl + (i % 4) * 0.002, ((i % 5) - 2) * 0.3)
place(amb, rustle(104.0, 0.5, 900, 5200) * 0.5, 0.0, 0.030)                # straw in the draught
for i, t in enumerate(np.arange(9.6, 64.0, 2.6)):                          # birds over the pen, by day
    if t > 25.0 and t < 40.0: continue
    f = 2500 + (i % 6) * 240
    place(amb, bird_chirp(0.14, f, f * 1.32), t, 0.024 + (i % 3) * 0.007, ((i % 4) - 1.5) * 0.4)
# the winter: a long cold wind and snow hiss
place(amb, wind(20.6, 1.0, 900) * 0.75, 84.88, 0.24)
place(amb, snowHiss(20.6, 1.0), 84.88, 0.030)
# the hall: room tone and a fluorescent buzz
place(sfx, lp(noise(32.4), 150) * 0.6, 123.0, 0.12, 0.0)
for i, t in enumerate(np.arange(123.4, 155.2, 1.55)):
    place(sfx, buzz(0.42, 0.5), t, 0.012, 0.2)
# dawn: the first birds, and a light wind
place(amb, wind(10.1, 1.0, 640) * 0.5, 155.44, 0.16)
for i, t in enumerate(np.arange(155.9, 164.9, 0.85)):
    f = 2700 + (i % 6) * 250
    place(sfx, bird_chirp(0.14, f, f * 1.3), t, 0.030 + (i % 3) * 0.008, ((i % 4) - 1.5) * 0.4)

AMB_LVL = [1.00, 0.95, 0.85, 0.90, 0.80, 0.70, 0.75, 1.00, 0.80, 1.00, 0.95, 1.00]
MUS_LVL = [0.95, 0.90, 0.85, 0.80, 0.85, 0.75, 0.70, 0.65, 0.80, 0.85, 0.95, 1.00]

def beat_env(levels, ramp=0.7):
    e = np.zeros(N)
    for i, lv in enumerate(levels):
        a, b = B[i], B[i + 1]
        ia, ib = int(a * SR), min(N, int(b * SR))
        e[ia:ib] = lv
        w = min(int(ramp * SR), (ib - ia) // 2)
        if i > 0 and w > 0:
            e[ia:ia + w] = np.linspace(levels[i - 1], lv, w)
        if w > 0:
            e[max(ia, ib - w):ib] = np.linspace(lv, levels[i + 1] if i + 1 < len(levels) else lv,
                                                min(w, ib - max(ia, ib - w)))
    return e
amb_env = beat_env(AMB_LVL)
sfx[:, 0] += amb[:, 0] * amb_env
sfx[:, 1] += amb[:, 1] * amb_env

# ---------------------------------------------------------------- beat 1: the gate swings at night
ev(1.00, 1, "she breathes in her sleep", breath(1.1), 0.15, -0.3)
ev(1.20, 1, "the hinge starts to turn", hinge(1.5), 0.34, 0.45)
ev(1.90, 1, "the gate leans out into the dark", groan(1.6), 0.22, 0.45)
ev(2.50, 1, "she lifts her head off the straw", rustle(0.55, 0.7, 700, 4000), 0.16, -0.3)
ev(3.10, 1, "the gate reaches wide", lay(hinge(0.9) * 0.7, woodhit(0.30)), 0.26, 0.5)
ev(3.25, 1, "her ears flick", rustle(0.16, 0.5, 900, 5000), 0.10, -0.35)
ev(6.70, 1, "her jaw works once", breath(0.55), 0.12, -0.3)

# ---------------------------------------------------------------- beat 2: four runs at the gate
RUNS = [(0.9, 3.2), (4.0, 6.3), (7.1, 9.4), (10.2, 12.5)]
for i, (a, b) in enumerate(RUNS):
    hit = a + 0.62 * (b - a)
    hoofrun(B[1] + a, B[1] + hit, 6, 0.30 + i * 0.02, -0.45, 0.35, 2, "she runs at the gate")
    ev(B[1] + hit, 2, "her skull meets the wood", woodhit(0.95), 0.46, 0.45)
    ev(B[1] + hit + 0.03, 2, "the gate slams on its hinge", gateRattle(0.85), 0.26, 0.45)
    hoofrun(B[1] + hit + 0.30, B[1] + hit + 0.85, 2, 0.22, 0.3, 0.0, 2, "she is thrown back")
ev(B[1] + 13.9, 2, "she stands there, breathing", breath(1.3), 0.15, 0.0)
ev(B[1] + 15.4, 2, "straw settling", rustle(0.7, 0.5, 800, 4200), 0.10, 0.2)

# ---------------------------------------------------------------- beat 3: she stops
hoofrun(B[2] + 0.6, B[2] + 1.72, 5, 0.30, -0.4, 0.35, 3, "one last run")
ev(B[2] + 1.72, 3, "the hit", woodhit(0.9), 0.44, 0.45)
ev(B[2] + 1.75, 3, "the gate answers", gateRattle(0.8), 0.24, 0.45)
ev(B[2] + 2.45, 3, "she stops dead, hooves skidding", rustle(0.45, 0.9, 600, 4200), 0.24, 0.1)
ev(B[2] + 3.00, 3, "she is breathing hard", breath(1.2), 0.16, 0.0)
ev(B[2] + 4.30, 3, "her legs fold", rustle(1.5, 0.8, 600, 3600), 0.18, 0.0)
ev(B[2] + 6.20, 3, "she goes down on the straw", settle(0.9), 0.24, 0.0)
ev(B[2] + 6.50, 3, "her head turns from the hill", rustle(0.4, 0.5, 800, 3800), 0.11, -0.1)
ev(B[2] + 9.20, 3, "the evening wind", wind(2.6, 1.0, 700), 0.14, 0.0)

# ---------------------------------------------------------------- beat 4: the lock breaks
ev(B[3] + 1.40, 4, "she sleeps", breath(1.2), 0.13, -0.3)
ev(B[3] + 2.20, 4, "rust flakes off the hasp", tick(0.05, 2400) * 0.5, 0.10, 0.4)
ev(B[3] + 3.00, 4, "the pin works loose", tick(0.06, 1700) * 0.8, 0.14, 0.4)
ev(B[3] + 3.55, 4, "and drops", whoosh(0.35, 0.16), 0.10, 0.4)
ev(B[3] + 3.90, 4, "into the straw", lay(tick(0.05, 1100) * 0.7, rustle(0.25, 0.5, 900, 4200)), 0.16, 0.4)
ev(B[3] + 4.70, 4, "the wind gets under the gate", wind(2.6, 1.0, 560), 0.20, 0.3)
ev(B[3] + 6.50, 4, "the gate swings open", hinge(2.5, 1.0), 0.36, 0.5)
ev(B[3] + 6.60, 4, "the wood groans with it", groan(2.0), 0.20, 0.5)
ev(B[3] + 9.05, 4, "it comes to rest, wide", woodhit(0.35), 0.20, 0.5)
ev(B[3] + 9.30, 4, "she lifts her head", rustle(0.6, 0.7, 700, 4000), 0.15, -0.3)
ev(B[3] + 10.10, 4, "she looks at it", breath(0.8), 0.13, -0.3)
ev(B[3] + 12.90, 4, "and closes her eyes", breath(1.0), 0.12, -0.3)
ev(B[3] + 14.60, 4, "the wind moves through the opening", wind(1.6, 1.0, 720), 0.13, 0.4)

# ---------------------------------------------------------------- beat 5: the young ones ask
for i, t0 in enumerate([1.2, 2.0, 2.8]):
    hoofrun(B[4] + t0, B[4] + t0 + 2.3, 6, 0.16, -0.5 + i * 0.2, 0.1 + i * 0.2, 5, "a young goat trots to the gate")
ev(B[4] + 6.45, 5, "one of them bleats at her", bleat(0.85, 470, 1.0), 0.30, 0.15)
ev(B[4] + 7.45, 5, "and again", bleat(0.65, 440, 0.85), 0.26, 0.15)
ev(B[4] + 8.25, 5, "a smaller one joins in", bleat(0.5, 520, 0.7), 0.20, 0.35)
ev(B[4] + 5.60, 5, "straw under their hooves", rustle(0.8, 0.4, 800, 4000), 0.09, 0.2)

# ---------------------------------------------------------------- beat 6: her answer, close
ev(B[5] + 0.50, 6, "she speaks without lifting her head", voiceLow(1.5, 138, 1.0, 3), 0.26, -0.05)
ev(B[5] + 2.30, 6, "it only looks open", voiceLow(1.4, 132, 0.95, 7), 0.24, -0.05)
ev(B[5] + 4.20, 6, "save your strength", voiceLow(1.2, 126, 0.85, 11), 0.22, -0.05)
ev(B[5] + 1.90, 6, "her jaw works", tick(0.04, 700) * 0.25, 0.07, -0.05)
ev(B[5] + 6.00, 6, "then nothing", breath(0.9), 0.12, -0.05)

# ---------------------------------------------------------------- beat 7: they lie down beside her
ROW = [(1.0, 2.4), (3.4, 2.4), (5.8, 2.4), (8.2, 2.4)]
for i, (t0, d) in enumerate(ROW):
    hoofrun(B[6] + t0, B[6] + t0 + d, 6, 0.15, -0.5 + i * 0.25, 0.0 + i * 0.25, 7, "a young one walks to her")
    ev(B[6] + t0 + d + 0.30, 7, "it looks at the scar", rustle(0.35, 0.4, 900, 4200), 0.09, -0.2 + i * 0.25)
    ev(B[6] + t0 + d + 1.00, 7, "its legs fold under it", rustle(1.1, 0.7, 600, 3600), 0.13, 0.0 + i * 0.25)
    ev(B[6] + t0 + d + 2.20, 7, "and it lies down", settle(0.75), 0.18, 0.0 + i * 0.25)
ev(B[6] + 12.40, 7, "four of them now, facing the open gate", wind(1.6, 1.0, 620), 0.12, 0.0)

# ---------------------------------------------------------------- beat 8: winter, the empty rack
for i, t in enumerate([2.0, 6.4, 9.8, 14.0]):
    ev(B[7] + t, 8, "the herd breathes, slow", breath(1.4), 0.10, -0.4 + i * 0.25)
for i, t in enumerate([3.2, 8.6, 16.4]):
    ev(B[7] + t, 8, "a hoof shifts in the snow", rustle(0.35, 0.5, 700, 3600) * 0.7, 0.10, -0.2 + i * 0.3)
ev(B[7] + 11.65, 8, "one of them lifts its head", rustle(0.55, 0.6, 800, 4000), 0.13, 0.1)
ev(B[7] + 12.60, 8, "and looks at the open gate", bleat(0.55, 400, 0.45), 0.13, 0.1)
ev(B[7] + 17.00, 8, "the wind crosses the pen", wind(3.0, 1.0, 820), 0.20, 0.0)

# ---------------------------------------------------------------- beat 9: the diagram
CYC = [(1.2, 2.8), (3.8, 5.4), (6.4, 8.0)]
for i, (a, b) in enumerate(CYC):
    hit = a + 0.52 * (b - a)
    hoofrun(B[8] + a, B[8] + hit, 5, 0.26 - i * 0.02, -0.3, 0.3, 9, "she pushes at the closed gate")
    ev(B[8] + hit, 9, "and is thrown back", woodhit(0.75), 0.36, 0.4)
ev(B[8] + 8.20, 9, "then she stops trying", wind(2.4, 1.0, 520), 0.12, 0.0)
ev(B[8] + 11.50, 9, "the gate swings open, above her", hinge(1.9, 0.9), 0.30, 0.45)
ev(B[8] + 11.60, 9, "the wood groans", groan(1.6), 0.18, 0.45)
ev(B[8] + 13.30, 9, "the name for it", pluck(2.4, 392.0) * 0.7, 0.16, 0.0)
ev(B[8] + 15.20, 9, "and she does not move", breath(1.2), 0.12, 0.0)

# ---------------------------------------------------------------- beat 10: the door that does not move
for i, t in enumerate([0.5, 0.9, 1.3, 1.7]):
    ev(B[9] + t, 10, "a person walks to the door", step(0.55), 0.20, -0.5 + i * 0.15)
ev(B[9] + 2.60, 10, "they push with the shoulder", lay(thud(0.35, 95, 52) * 0.9, gateRattle(0.35)), 0.30, -0.1)
ev(B[9] + 2.65, 10, "the door does not move", bp(noise(0.14), 300, 2400) * 0.4, 0.12, -0.1)
ev(B[9] + 4.70, 10, "they push again", lay(thud(0.35, 90, 50) * 0.85, gateRattle(0.30)), 0.26, -0.1)
ev(B[9] + 5.70, 10, "the official waves them off", voiceLow(2.2, 165, 0.9, 5), 0.18, 0.35)
ev(B[9] + 9.25, 10, "the form is stamped", lay(thud(0.22, 240, 150) * 0.7, tick(0.05, 2200) * 0.6), 0.24, 0.25)
ev(B[9] + 10.55, 10, "and handed back", paper(0.45), 0.16, 0.1)
ev(B[9] + 12.20, 10, "the queue shuffles", rustle(0.6, 0.4, 600, 3600), 0.10, -0.45)
ev(B[9] + 13.80, 10, "nobody moves up", step(0.4), 0.10, -0.5)

# ---------------------------------------------------------------- beat 11: the door is open
for i, t in enumerate([2.1, 2.7, 3.3, 3.9, 4.5]):
    ev(B[10] + t, 11, "the young one walks to the open door", step(0.55), 0.18, -0.5 + i * 0.1)
ev(B[10] + 4.90, 11, "and stops", rustle(0.25, 0.5, 700, 3800), 0.09, -0.1)
ev(B[10] + 5.60, 11, "the older one holds their arm", voiceLow(2.6, 140, 0.95, 9), 0.20, -0.3)
ev(B[10] + 7.40, 11, "shows them the scar", voiceLow(1.8, 132, 0.8, 13), 0.16, -0.3)
ev(B[10] + 11.35, 11, "the older one sits down beside them", settle(0.7), 0.16, -0.35)
ev(B[10] + 12.45, 11, "the young one stays", settle(0.6), 0.14, -0.1)
ev(B[10] + 14.20, 11, "the light through the opening", wind(1.8, 1.0, 780), 0.10, 0.3)

# ---------------------------------------------------------------- beat 12: one walks through
hoofrun(B[11] + 1.9, B[11] + 4.9, 5, 0.20, -0.3, 0.3, 12, "a young goat crosses the pen")
ev(B[11] + 5.30, 12, "it looks back at her", breath(0.7), 0.12, 0.0)
hoofrun(B[11] + 6.5, B[11] + 8.6, 4, 0.16, 0.3, 0.6, 12, "then its hooves find the grass")
ev(B[11] + 8.10, 12, "out in the grass, it bleats", bleat(0.7, 500, 0.5), 0.16, 0.55)
ev(B[11] + 9.30, 12, "and the morning comes up", wind(1.2, 1.0, 700), 0.10, 0.0)

# ---------------------------------------------------------------- music: one chord per place
chords = [
    (0.0, 9.6, [110.0, 164.81, 220.0], 0.30),
    (9.0, 16.6, [98.0, 146.83, 196.0], 0.34),
    (25.6, 12.7, [87.31, 130.81, 174.61], 0.30),
    (38.3, 16.1, [82.41, 123.47, 164.81], 0.28),
    (54.4, 9.9, [110.0, 164.81, 261.63], 0.28),
    (64.3, 7.0, [103.83, 155.56, 207.65], 0.24),
    (71.3, 13.6, [98.0, 146.83, 196.0], 0.26),
    (84.9, 20.6, [73.42, 110.0, 146.83], 0.30),
    (105.5, 17.5, [92.5, 138.59, 185.0], 0.26),
    (123.0, 15.6, [65.41, 98.0, 130.81], 0.30),
    (138.6, 16.9, [87.31, 130.81, 196.0], 0.30),
    (155.4, 10.1, [110.0, 164.81, 220.0], 0.30),
]
for a, b, fr, g in chords:
    place(music, pad_chord(b + 1.2, fr, 1.0), a, g * 0.55)
for t, f in ((3.0, 440.0), (9.0, 392.0), (15.0, 349.23), (21.0, 392.0), (27.0, 440.0),
             (33.0, 329.63), (39.0, 349.23), (45.0, 329.63), (51.0, 293.66), (57.0, 329.63),
             (63.0, 392.0), (69.0, 440.0), (75.0, 392.0), (81.0, 349.23), (87.0, 329.63),
             (93.0, 293.66), (99.0, 261.63), (105.0, 293.66), (111.0, 329.63), (117.0, 293.66),
             (123.0, 246.94), (129.0, 261.63), (135.0, 293.66), (141.0, 329.63), (147.0, 349.23),
             (153.0, 392.0), (159.0, 440.0), (164.0, 523.25)):
    place(music, pluck(1.8, f), t, 0.24)

# ---------------------------------------------------------------- duck under his voice
NARR = os.environ.get("NARR", os.path.join(HERE, "..", "audio", "narr09.wav"))
if not os.path.exists(NARR):
    raise SystemExit(
        "no narration wav at %s\n"
        "make it from the shipped layer first:\n"
        "  ffmpeg -y -i assets/audio/narr09.mp3 assets/audio/narr09.wav\n"
        "or point NARR at another 48 kHz wav." % os.path.abspath(NARR))
with wave.open(NARR) as wf:
    sr = wf.getframerate(); ch = wf.getnchannels()
    raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
voice = raw.reshape(-1, ch).mean(axis=1)
if sr != SR:
    idx = (np.arange(int(len(voice) * SR / sr)) * sr / SR).astype(int)
    voice = voice[np.clip(idx, 0, len(voice) - 1)]
music_env = beat_env(MUS_LVL, 1.1)
music[:, 0] *= music_env; music[:, 1] *= music_env

vpad = np.zeros(N); m = min(len(voice), N); vpad[:m] = voice[:m]
win = n_(0.02)
env_v = np.sqrt(np.convolve(vpad ** 2, np.ones(win) / win, mode="same"))
env_v /= max(env_v.max(), 1e-9)
k = 40
sm = np.ones(N); a = np.exp(-1.0 / (SR * 0.06))
acc = 0.0
for i in range(N):
    acc = a * acc + (1 - a) * env_v[i]
    sm[i] = acc
duck = 1.0 / (1.0 + k * sm)
duck = 0.28 + 0.72 * duck
for c in range(2):
    sfx[:, c] *= duck
    music[:, c] *= duck

mix = np.zeros((N, 2))
mix[:, 0] = vpad * 1.0 + sfx[:, 0] * 1.45 + music[:, 0] * 0.9
mix[:, 1] = vpad * 1.0 + sfx[:, 1] * 1.45 + music[:, 1] * 0.9
peak = np.abs(mix).max()
mix *= 0.89 / peak if peak > 0.89 else 1.0

def wr(path, x):
    y = np.clip(x, -1, 1)
    with wave.open(path, "w") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((y * 32767).astype(np.int16).tobytes())

OUT = os.environ.get("OUT", os.path.join(HERE, "build"))
os.makedirs(OUT, exist_ok=True)
wr(os.path.join(OUT, "sfx09.wav"), sfx)
wr(os.path.join(OUT, "music09.wav"), music)
wr(os.path.join(OUT, "mix09.wav"), mix)

def db(x):
    return round(20 * np.log10(max(np.sqrt((x ** 2).mean()), 1e-9)), 1)
print("events", len(events), "dur", round(N / SR, 2))
print("peak sfx", round(float(np.abs(sfx).max()), 3), "music", round(float(np.abs(music).max()), 3),
      "mix", round(float(np.abs(mix).max()), 3), "clip", int((np.abs(mix) > 1).sum()))
print("rms voice", db(vpad), "sfx", db(sfx), "music", db(music), "mix", db(mix))
import json
json.dump(events, open(os.path.join(OUT, "events09.json"), "w"), indent=0)
