"""audio.py - the sound bed, synthesised in code.

Every visible action gets its own effect, every place gets its own air, and
music follows the space the camera is in. Everything ducks under the voice:
the narration sits 20-25 dB above the bed, and nothing steps on a word.
"""

import math
import wave

import numpy as np

SR = 44100


def _t(dur):
    return np.arange(int(dur * SR), dtype=np.float32) / SR


def _env(n, attack=0.01, decay=0.3, curve=3.0):
    a = max(1, int(attack * SR))
    e = np.ones(n, dtype=np.float32)
    e[:a] = np.linspace(0, 1, a)
    tail = np.linspace(0, 1, max(1, n - a)) ** curve
    e[a:] = 1 - tail
    return e


def _bp(x, lo, hi):
    """Band-pass in the frequency domain: fast, and enough for wind and scrape."""
    x = np.asarray(x, dtype=np.float32)
    n = len(x)
    if n == 0:
        return x
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = np.ones_like(freqs)
    if lo > 0:
        mask *= 1.0 / (1.0 + (lo / np.maximum(freqs, 1e-6)) ** 4)
    if hi < SR / 2:
        mask *= 1.0 / (1.0 + (freqs / hi) ** 4)
    return np.fft.irfft(spec * mask, n=n).astype(np.float32)


def wind(dur=8.0, gain=0.5):
    x = np.random.default_rng(3).normal(0, 1, int(dur * SR)).astype(np.float32)
    body = _bp(x, 120, 900)
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.11 * _t(dur) + 0.7)
    return body * lfo * gain * 0.5


def birds(dur=3.0, gain=0.4, seed=5):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR), dtype=np.float32)
    t = 0.0
    while t < dur - 0.3:
        f0 = rng.uniform(2200, 3400)
        d = rng.uniform(0.06, 0.13)
        n = int(d * SR)
        tt = _t(d)
        chirp = np.sin(2 * np.pi * (f0 * tt + rng.uniform(-900, 900) * tt ** 2)) * _env(n, 0.005, d, 2.0)
        i = int(t * SR)
        out[i:i + n] += chirp[:len(out[i:i + n])]
        t += rng.uniform(0.18, 0.5)
    return out * gain


def bell(dur=2.4, f=880.0, gain=0.5):
    tt = _t(dur)
    parts = [(1.0, 1.0), (2.76, 0.55), (5.4, 0.3), (8.9, 0.15)]
    out = np.zeros_like(tt)
    for mult, amp in parts:
        out += amp * np.sin(2 * np.pi * f * mult * tt) * np.exp(-tt * (2.0 + mult * 0.9))
    return out * _env(len(tt), 0.002, dur, 4.0) * gain


def thud(dur=0.5, gain=0.8, f=62.0):
    tt = _t(dur)
    body = np.sin(2 * np.pi * f * tt * (1 - 0.3 * tt)) * np.exp(-tt * 14)
    n = np.random.default_rng(9).normal(0, 1, len(tt)) * np.exp(-tt * 40)
    return (body + 0.3 * n) * gain


def snap(dur=0.25, gain=0.7):
    tt = _t(dur)
    n = np.random.default_rng(4).normal(0, 1, len(tt))
    crack = n * np.exp(-tt * 60)
    ping = np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 22) * 0.4
    return (crack + ping) * gain


def scrape(dur=0.6, gain=0.4, lo=600, hi=2600):
    x = np.random.default_rng(6).normal(0, 1, int(dur * SR)).astype(np.float32)
    return _bp(x, lo, hi) * _env(int(dur * SR), 0.02, dur, 2.0) * gain * 2.0


def paper(dur=0.4, gain=0.35):
    return scrape(dur, gain, 1200, 4200)


def steps(dur=2.0, gain=0.35, n=4, seed=8):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR), dtype=np.float32)
    for i in range(n):
        t = i * dur / n
        d = 0.12
        tt = _t(d)
        th = np.sin(2 * np.pi * 120 * tt) * np.exp(-tt * 30)
        nz = rng.normal(0, 1, len(tt)) * np.exp(-tt * 55) * 0.5
        s = int(t * SR)
        out[s:s + len(tt)] += (th + nz)[:len(out[s:s + len(tt)])]
    return out * gain


def room_tone(dur=10.0, gain=0.18):
    x = np.random.default_rng(12).normal(0, 1, int(dur * SR)).astype(np.float32)
    return _bp(x, 40, 220) * gain * 3.0


def flap(dur=0.6, gain=0.35, n=3, seed=11):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR), dtype=np.float32)
    for i in range(n):
        d = 0.09
        tt = _t(d)
        nz = rng.normal(0, 1, len(tt)) * np.exp(-tt * 25)
        s = int((i * dur / n) * SR)
        out[s:s + len(tt)] += nz[:len(out[s:s + len(tt)])]
    return _bp(out, 200, 1800) * gain * 2.0


def crowd(dur=8.0, gain=0.22, seed=13):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, int(dur * SR)).astype(np.float32)
    body = _bp(x, 180, 1400)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * _t(dur))
    return body * lfo * gain


def buzz(dur=0.9, gain=0.5):
    tt = _t(dur)
    out = np.sin(2 * np.pi * 165 * tt) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * tt)))
    return out * _env(len(tt), 0.01, dur, 2.0) * gain


def click(dur=0.12, gain=0.4):
    tt = _t(dur)
    return np.random.default_rng(2).normal(0, 1, len(tt)) * np.exp(-tt * 120) * gain


SFX = {
    "wind": wind, "birds": birds, "bell": bell, "clang": lambda **k: bell(f=740, **k),
    "thud": thud, "snap": snap, "scrape": scrape, "paper": paper, "steps": steps,
    "room_tone": room_tone, "flap": flap, "crowd": crowd, "buzz": buzz, "click": click,
}


def pad(dur, root=110.0, gain=0.16, mode="minor"):
    """A soft music bed: root, fifth and a third, slow swell, no rhythm."""
    tt = _t(dur)
    third = root * (1.2 if mode == "minor" else 1.25)
    out = (0.5 * np.sin(2 * np.pi * root * tt) +
           0.3 * np.sin(2 * np.pi * root * 1.5 * tt) +
           0.22 * np.sin(2 * np.pi * third * tt))
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * tt - 1.2)
    return out * swell * gain


def place(name, dur, gain=1.0):
    """The air of a place: its ambience, its music, its distance."""
    beds = {
        "orchard_dawn": [birds(dur, 0.30), wind(dur, 0.18), pad(dur, 132, 0.10)],
        "orchard_day": [birds(dur, 0.22), wind(dur, 0.24), pad(dur, 147, 0.09)],
        "pen_night": [wind(dur, 0.30), room_tone(dur, 0.10), pad(dur, 98, 0.12, "minor")],
        "pen_day": [birds(dur, 0.16), wind(dur, 0.22), pad(dur, 124, 0.08)],
        "hall": [crowd(dur, 0.20), room_tone(dur, 0.14), steps(dur, 0.10, max(2, int(dur / 1.4))),
                 pad(dur, 104, 0.10)],
        "room_night": [room_tone(dur, 0.12), wind(dur, 0.10), pad(dur, 92, 0.10, "minor")],
        "village_night": [wind(dur, 0.22), birds(dur, 0.08), pad(dur, 87, 0.12, "minor")],
        "town_night": [crowd(dur, 0.16), wind(dur, 0.16), pad(dur, 98, 0.11, "minor")],
        "hill_dusk": [wind(dur, 0.26), birds(dur, 0.14), pad(dur, 118, 0.10)],
    }
    parts = beds.get(name, [wind(dur, 0.2), pad(dur, 110, 0.09)])
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    for p in parts:
        p = p[:n]
        out[:len(p)] += p * gain
    return out


def duck(bed, voice, amount=0.55, smooth=0.25):
    """Sidechain: the bed drops under the voice so no word is stepped on."""
    if voice is None:
        return bed
    n = min(len(bed), len(voice))
    env = np.abs(voice[:n]).astype(np.float32)
    k = max(1, int(smooth * SR))
    # moving average by cumulative sum: a plain convolve with a 0.25 s kernel
    # over a whole film is billions of operations
    cs = np.cumsum(np.pad(env, (k, 0), mode="edge"))
    env = (cs[k:] - cs[:-k]) / float(k)
    env = np.clip(env / (np.max(env) + 1e-6), 0, 1)
    gain = 1.0 - amount * env
    out = bed.copy()
    out[:n] *= gain
    return out


def write(path, x, sr=SR, stereo=True):
    x = np.asarray(x, dtype=np.float32)
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    if peak > 0.98:            # never clip
        x = x * (0.98 / peak)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2 if stereo else 1)
        w.setsampwidth(2)
        w.setframerate(sr)
        if stereo:
            w.writeframes(np.repeat(pcm, 2).tobytes())
        else:
            w.writeframes(pcm.tobytes())


def read(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        ch = w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data


def voiced_segments(x, sr=SR, floor_db=-34.0, min_gap=0.22, min_len=0.08):
    """Voiced spans of a narration take, for caption timing.

    Speech arrives in phrases; word boundaries inside a phrase cannot be found
    by silence, so the caption layer spreads a phrase's words across its span
    by syllables instead of guessing onsets.
    """
    hop = int(0.02 * sr)
    frames = len(x) // hop
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12)
                    for i in range(frames)])
    db = 20 * np.log10(rms + 1e-9)
    if len(db) == 0:
        return [(0.0, len(x) / sr)]
    thr = np.percentile(db, 92) + floor_db
    active = db > thr
    segs = []
    start = None
    gap = 0
    for i, a in enumerate(active):
        if a and start is None:
            start = i
            gap = 0
        elif a and start is not None:
            gap = 0
        elif not a and start is not None:
            gap += 1
            if gap * 0.02 > min_gap:
                s, e = start * 0.02, (i - gap) * 0.02
                if e - s >= min_len:
                    segs.append((s, e))
                start = None
    if start is not None:
        segs.append((start * 0.02, len(x) / sr))
    return segs
