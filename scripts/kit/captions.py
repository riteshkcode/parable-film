"""captions.py - the caption layer.

The rules, all of them from the corrections the films were judged on:

* the words are the script's words, verbatim, in order - never paraphrased;
* two or three words on screen at a time, never one alone, never four;
* a chunk appears on its first spoken word, never before it;
* one line, never wrapped, ink inside 80% of the frame width;
* no background, no panel, no scrim, no outline;
* drawn in screen space after the camera is released, so it can never ride
  the camera or drift inside a beat;
* the same band in every beat: rows 1402-1445, baseline 1441;
* the band is composed empty - nothing that carries meaning sits behind it.
"""

import math
import re

from PIL import ImageFont

from .canvas import CAP_BASELINE, CAP_SAFE, W

VOWELS = "aeiouy"


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    groups = re.findall(r"[%s]+" % VOWELS, w)
    n = len(groups)
    if w.endswith("e") and n > 1:
        n -= 1
    return max(1, n)


def words(line):
    return [w for w in line.split() if w]


def _split_points(ws):
    """Indexes where a chunk may break: after punctuation, and after any word."""
    out = set()
    for i, w in enumerate(ws):
        if w.endswith((",", ".", ";", ":", "?", "!", "—")):
            out.add(i)
    return out


def _group(ws, max_words=3, min_words=2):
    """Group words into 2-3 word chunks, preferring punctuation breaks."""
    n = len(ws)
    if n == 0:
        return []
    if n <= max_words:
        return [list(range(n))]
    punct = _split_points(ws)
    # target chunk count so no chunk falls to one word
    k = max(1, int(round(n / 2.5)))
    while n / k > max_words:
        k += 1
    while n / k < min_words and k > 1:
        k -= 1
    # choose boundaries near the ideal, snapping to punctuation when close
    bounds = [0]
    for j in range(1, k):
        ideal = round(j * n / k)
        best = ideal
        for d in (0, 1, -1, 2, -2):
            c = ideal + d
            if 0 < c < n and (c - 1) in punct:
                best = c
                break
        if best <= bounds[-1]:
            best = bounds[-1] + min_words
        if n - best < min_words:
            best = n - min_words
        bounds.append(best)
    bounds.append(n)
    out = []
    for a, b in zip(bounds, bounds[1:]):
        if b > a:
            out.append(list(range(a, b)))
    # merge any one-word chunk into a neighbour, then re-split if that makes 4
    fixed = []
    for ch in out:
        if len(ch) == 1 and fixed:
            fixed[-1].extend(ch)
        else:
            fixed.append(ch)
    final = []
    for ch in fixed:
        if len(ch) <= max_words:
            final.append(ch)
        else:
            mid = len(ch) // 2
            final.append(ch[:mid])
            final.append(ch[mid:])
    return final


def chunk(line, t0, t1, segments=None):
    """Turn one spoken line into caption cards with their own start times.

    segments: optional list of (start, end) voiced spans measured from the
    narration (an RMS envelope). Without them the line is spread evenly by
    syllables across t0..t1.
    """
    ws = words(line)
    if not ws:
        return []
    groups = _group(ws)
    syl = [syllables(w) for w in ws]
    total = sum(syl) or 1

    # per-word start times
    starts = [0.0] * len(ws)
    if segments:
        # distribute words across voiced spans, proportional to syllables
        seg_syl = []
        i = 0
        for (s, e) in segments:
            share = max(1, round(len(ws) * (e - s) / max(1e-6, sum(x[1] - x[0] for x in segments))))
            take = min(share, len(ws) - i)
            seg_syl.append((s, e, i, i + take))
            i += take
        if i < len(ws):
            s, e, a, b = seg_syl[-1]
            seg_syl[-1] = (s, e, a, len(ws))
        for (s, e, a, b) in seg_syl:
            if b <= a:
                continue
            span = sum(syl[a:b]) or 1
            acc = 0.0
            for j in range(a, b):
                starts[j] = s + (e - s) * (acc / span)
                acc += syl[j]
    else:
        span = max(0.1, t1 - t0)
        acc = 0.0
        for j in range(len(ws)):
            starts[j] = t0 + span * (acc / total)
            acc += syl[j]

    cards = []
    for g in groups:
        txt = " ".join(ws[i] for i in g)
        cards.append({"text": txt, "start": round(starts[g[0]], 3),
                      "words": [ws[i] for i in g]})
    for i, c in enumerate(cards):
        c["end"] = cards[i + 1]["start"] if i + 1 < len(cards) else round(t1, 3)
    return cards


def load_font(path, size):
    return ImageFont.truetype(path, size)


def text_width(font, txt):
    box = font.getbbox(txt)
    return box[2] - box[0]


def check(cards, font, safe=CAP_SAFE):
    """Every card must be one line and fit inside the safe width.

    A card that does not fit is split into two cards of its own words; the
    type size is never shrunk to make a long card fit.
    """
    ok, problems = [], []
    for c in cards:
        if len(c["words"]) <= 3 and text_width(font, c["text"]) <= safe:
            ok.append(c)
            continue
        if len(c["words"]) > 1:
            mid = (len(c["words"]) + 1) // 2
            a = " ".join(c["words"][:mid])
            b = " ".join(c["words"][mid:])
            span = max(0.05, c["end"] - c["start"])
            ok.append({"text": a, "words": c["words"][:mid], "start": c["start"],
                       "end": round(c["start"] + span / 2, 3)})
            ok.append({"text": b, "words": c["words"][mid:],
                       "start": round(c["start"] + span / 2, 3), "end": c["end"]})
            problems.append("split '%s'" % c["text"])
        else:
            problems.append("too wide: '%s'" % c["text"])
    for c in ok:
        if len(c["words"]) == 1:
            problems.append("one word alone: '%s'" % c["text"])
    return ok, problems


def draw(draw_ctx, cards, t, font, colour):
    """Draw the card that is live at time t, screen-locked and centred."""
    for c in cards:
        if c["start"] <= t < c["end"]:
            wpx = text_width(font, c["text"])
            draw_ctx.text(((W - wpx) / 2.0, CAP_BASELINE), c["text"], font=font,
                          fill=colour, anchor="ls")
            return c
    return None


def band_ink(px, band, colour, tol=40):
    """Measure the caption's ink in a rendered frame: (x0, x1, centre, rows).

    Used by the audit to prove the caption is identical in position at every
    point inside a beat, not just on the frame it was checked on.
    """
    x0, y0, x1, y1 = px
    xs, ys = [], []
    for y in range(band[0], band[1] + 1):
        for x in range(x0, x1):
            r, g, b = px[x, y][:3]
            if abs(r - colour[0]) < tol and abs(g - colour[1]) < tol and abs(b - colour[2]) < tol:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (min(xs), max(xs), sum(xs) / len(xs), (min(ys), max(ys)))
