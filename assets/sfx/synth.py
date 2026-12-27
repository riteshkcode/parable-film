"""Small synthesis toolkit for the film's sound bed. numpy only."""
import numpy as np

SR = 48000
rng = np.random.default_rng(7)

def n_(dur):
    return int(round(dur * SR))

def env(n, a=0.005, d=0.05, curve=2.0):
    e = np.ones(n)
    na, nd = max(1, n_(a)), max(1, n_(d))
    na, nd = min(na, n), min(nd, n)
    e[:na] = np.linspace(0, 1, na) ** 0.7
    e[n - nd:] *= np.linspace(1, 0, nd) ** curve
    return e

def noise(dur):
    return rng.standard_normal(n_(dur)).astype(np.float64)

def fft_filter(x, lo=None, hi=None):
    """fast smooth band filter: 4th-order rolloffs in the frequency domain"""
    n = len(x)
    if n < 8:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    m = np.ones_like(f)
    if hi:
        m = m / (1.0 + (f / hi) ** 4)
    if lo:
        m = m * (1.0 - 1.0 / (1.0 + (f / lo) ** 4))
    return np.fft.irfft(X * m, n)

def lp(x, cut):
    return fft_filter(x, None, cut)

def hp(x, cut):
    return fft_filter(x, cut, None)

def bp(x, lo, hi):
    return fft_filter(x, lo, hi)

def fade(x, a=0.01, d=0.05):
    return x * env(len(x), a, d, 1.6)

# ---- instruments -------------------------------------------------------------
def thud(dur=0.30, f0=90, f1=44, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur) ** 0.5
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 14)
    click = bp(noise(dur), 300, 2400) * np.exp(-t * 60) * 0.35
    return (body + click) * amp

def glass(dur=0.55, f=2100, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    parts = [(1.0, 1.0, 26), (2.71, 0.5, 34), (5.13, 0.28, 46), (8.4, 0.14, 60)]
    x = np.zeros(n)
    for m, a, d in parts:
        x += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * d)
    x += bp(noise(dur), 2000, 9000) * np.exp(-t * 90) * 0.25
    return x * amp * 0.5

def scrape(dur=0.25, lo=900, hi=5000, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    x = bp(noise(dur), lo, hi)
    wob = 0.6 + 0.4 * np.sin(2 * np.pi * 27 * t + rng.random() * 6)
    return x * wob * env(n, 0.01, 0.08, 1.4) * amp

def paper(dur=0.30, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    x = bp(noise(dur), 1800, 9000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * t)))
    return x * env(n, 0.02, 0.12, 1.5) * amp

def rustle(dur=0.5, amp=1.0, lo=700, hi=6000):
    n = n_(dur); t = np.arange(n) / SR
    x = bp(noise(dur), lo, hi) * (0.5 + 0.5 * np.sin(2 * np.pi * 3.5 * t))
    return x * env(n, 0.05, 0.2, 1.2) * amp

def wind(dur, amp=1.0, cut=520):
    n = n_(dur); t = np.arange(n) / SR
    x = lp(noise(dur), cut)
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.11 * t + 1.2) * np.sin(2 * np.pi * 0.043 * t)
    return x * lfo * amp * 3.0

def bird_chirp(dur=0.14, f0=2600, f1=3600, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x += 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * env(n, 0.008, 0.05, 1.5) * amp * 0.5

def cricket(dur=0.6, f=4400, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    pulse = (np.sin(2 * np.pi * 24 * t) > 0.2).astype(float)
    x = np.sin(2 * np.pi * f * t) * pulse
    return x * env(n, 0.01, 0.1, 1.2) * amp * 0.22

def buzz(dur=0.42, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * 168 * t)) * 0.5 + 0.5 * np.sin(2 * np.pi * 84 * t)
    x = lp(x, 900)
    gate = np.ones(n)
    ramp = n_(0.03)
    gate[:ramp] = np.linspace(0, 1, ramp); gate[-ramp:] = np.linspace(1, 0, ramp)
    return x * gate * amp * 0.35

def murmur(dur, amp=1.0, voices=4, seed=0):
    r = np.random.default_rng(seed + 3)
    n = n_(dur); t = np.arange(n) / SR
    x = np.zeros(n)
    for v in range(voices):
        f0 = 110 + r.random() * 90
        src = np.sign(np.sin(2 * np.pi * f0 * t + r.random() * 6)) * 0.4
        src += 0.6 * np.sin(2 * np.pi * f0 * 2 * t)
        form = lp(src, 700 + 500 * r.random())
        rate = 2.2 + r.random() * 3.5
        form *= 0.4 + 0.6 * np.clip(np.sin(2 * np.pi * rate * t + r.random() * 6), 0, 1)
        x += form
    x = lp(x / voices, 2200)
    return x * env(n, 0.15, 0.25, 1.0) * amp * 0.5

def clank(dur=0.9, f=520, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    parts = [(1.0, 1.0, 5.5), (2.4, 0.7, 7.0), (3.9, 0.45, 9.0), (5.6, 0.3, 11.0), (8.1, 0.18, 14.0)]
    x = np.zeros(n)
    for m, a, d in parts:
        x += a * np.sin(2 * np.pi * f * m * t + rng.random()) * np.exp(-t * d)
    x += bp(noise(dur), 600, 6000) * np.exp(-t * 55) * 0.4
    return x * amp * 0.5

def whoosh(dur=0.6, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    x = bp(noise(dur), 220, 2600)
    return x * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4 * amp

def tick(dur=0.06, f=1800, amp=1.0):
    n = n_(dur); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 220)
    x += bp(noise(dur), 1500, 7000) * np.exp(-t * 300) * 0.5
    return x * amp * 0.5

def pad_chord(dur, freqs, amp=1.0, detune=0.4):
    n = n_(dur); t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for k in (1, 2, 3):
            x += (1.0 / k) * np.sin(2 * np.pi * f * k * t + rng.random() * 6)
        x += 0.5 * np.sin(2 * np.pi * (f + detune) * t)
    return x * env(n, min(1.2, dur * 0.3), min(1.6, dur * 0.35), 1.0) * amp / (len(freqs) * 4.5)

def pluck(dur=1.2, f=440, amp=1.0, damp=0.996):
    n = n_(dur)
    buf = rng.standard_normal(n)
    out = np.zeros(n)
    d = max(2, int(SR / f))
    for i in range(n):
        v = buf[i] if i < d else 0.5 * (out[i - d] + out[i - d - 1]) * damp
        out[i] = v
    return out * env(n, 0.004, dur * 0.5, 1.2) * amp * 0.6
