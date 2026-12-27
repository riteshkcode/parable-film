"""timing.py - beat lengths.

A beat holds only as long as its own audio. With narration, the beat is the
wav's real length. Without it (a demo, or a draft before the voice exists),
the beat is the line at a story pace of about 2.0 words per second, which is
the rate the finished films actually measured.
"""

import wave

WORDS_PER_SECOND = 2.0
LINE_GAP = 0.28


def wav_seconds(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def beat_seconds(beat):
    if beat.get("seconds"):
        return float(beat["seconds"])
    if beat.get("narration"):
        return wav_seconds(beat["narration"])
    n = len(beat["line"].split())
    return max(1.2, n / WORDS_PER_SECOND) + LINE_GAP


def lead_silence(path, floor_db=-38.0):
    """Where the first word lands, so nothing plays before the voice."""
    from . import audio
    x = audio.read(path)
    segs = audio.voiced_segments(x, floor_db=floor_db)
    return segs[0][0] if segs else 0.0
