---
name: parable-film
description: Turn a story script into a finished 9:16 narrated animation film in a flat, hand-inked vector look. Use when someone wants a fable, parable or "story with a lesson" made as a vertical video with a voiceover, short captions, one continuous camera and full sound design. Covers the beat sheet, the render, the mandatory audit and the delivery page.
---

# Parable film

A script goes in, a finished vertical film comes out: 1080x1920, one narrator,
two-or-three-word captions, one continuous camera through one connected world,
a sound effect for every visible action, and a delivery page that plays in the
browser on a phone.

This skill is the pipeline as it was actually built and corrected over three
films. The craft rules in `references/` are not suggestions; each one exists
because a delivered cut was rejected without it.

## What it makes

- 9:16, usually 40 s to 2 min 45 s, driven by the narration's real length.
- Flat vector world drawn in code: no photo textures, no 3D, no AI-painted
  plates. Cream ink, flat fills, paper grain, restrained glow.
- Captions of two or three words, appearing on their first spoken word, one
  line, no background, composed into an empty band.
- One camera path through one connected set. No cuts. The angle changes every
  two or three seconds; the camera carries the change.
- A synthesised bed: ambience per place, an effect for every action, a music
  pad that follows the space, all ducked under the voice.
- A numbered beat sheet for approval, and an audit report on the finished file.

## The assets: same type, same sound, same voice

`assets/` carries the real files from the film this skill was built on, not
notes about them: the two Noto Sans Display weights with their OFL licence, the
Python that generates every sound in the bed, the three rendered audio layers
(sfx, music, voice alone), and twenty seconds of the narrator.

Use them. A film is the same film because it is set in the same type and built
from the same generator and the same voice. `references/film-assets.md` has the
exact caption and label spec, how to run the generator, and the voice's engine,
name and instruction string, plus what to do when the engine has no such voice.

**The licence travels with the fonts.** `assets/fonts/OFL-1.1.txt` is the SIL
Open Font License 1.1 for both `.ttf` files. It stays beside them, and it goes
along in every copy of this skill you pass on, zip, fork or install. Never ship
the fonts without it.

- Set the caption face and size from the spec (`font`, `caption_size`), never
the system default.
- Build the bed from `assets/sfx/bed09.py` and `synth.py`. Not a sample library,
not a stock pack, not the kit's demo sounds.
- Use the pack's voice, with its instruction string word for word, and one
  voice for the whole series.

## The order of work (do not reorder)

1. **Read the script and the brief.** Keep the writer's words exactly. Do not
   rewrite, shorten or pad a line. If a line seems broken, quote it back and
   ask; never invent a replacement.
2. **Beat sheet in text.** One beat per sentence or clause group, each with:
   the line, the place, the light, and the one physical action that carries the
   line. A beat with no action is a beat that will be rejected.
3. **Cast check.** Draw the characters large and look at them before building
   beats: `python3 scripts/cast_sheet.py`. If a figure does not read at this
   size it will not read on a phone. See `references/anatomy.md`.
4. **The visual sheet. One frame per beat, numbered, in story order.** This is
   the gate. Send the sheet and nothing else. Do not render a film before the
   sheet is approved — a wrong look caught here costs one image, not a render.
   `python3 scripts/render.py sheet --spec <spec>`
5. **The film**, once the sheet is approved, with every outstanding note in the
   same pass. `python3 scripts/render.py film --spec <spec>`
6. **The audit.** Sample the finished film at 1 fps and read every frame; run
   the two-second action pass; fix what it finds; sample again. The sheet can
   never show a pose that breaks between frames, so the audit looks at the
   film, not the sheet. `python3 scripts/render.py audit --spec <spec>`
7. **Deliver a private File page with in-browser playback**, plus the beat
   sheet, plus the honest list of what is still weak. A Drive link is not a
   delivery: people cannot play Drive video on a phone.

Every gate exists because skipping it produced a rejected cut. See
`references/review-gates.md` for what each gate checks and how to report it.

## Hard rules

These were each stated by the person the films are for, after seeing a defect.

**Words**
- The narration is the script, verbatim, in one continuous take. No seams
  between sentences: cut the take into line segments, never re-record lines
  separately if a continuous read is possible.
- Captions use the script's own words in order. Never paraphrase, never cut a
  caption mid-clause, never end one on a comma.
- Two or three words on screen at a time. Never one word alone, never four.
- A caption appears on its first spoken word and goes when the next arrives.

**Picture**
- Nothing may look like a stick figure: full bodies, jointed limbs, hands with
  a thumb, feet with a heel and a toe, faces with a brow and a mouth.
- Nothing floats, detaches, or drifts in from a frame edge. No arm, hand, leg
  or head on screen without the body it belongs to.
- Nothing that should read whole is cut by the frame edge.
- No region of the frame is left as one flat fill. Every interior has a floor
  that runs to the bottom edge; every exterior has a ground with texture.
- The caption band is composed empty: no animal, fence, trough, counter or
  prop behind the words in any frame of any beat.
- The camera is always moving, and the angle changes every two to three
  seconds. Nothing sits on one angle for more than about three seconds.

**Sound**
- An effect for every visible action, timed to the frame it happens on.
- Ambience per place; music that changes with the space, not with a cut.
- The voice sits 20-25 dB above the bed. Nothing steps on a word.
- The bed is generated from `assets/sfx/bed09.py`, never licensed from a
  library and never left to a preset. The film's sound is the code that made
  it; see `references/film-assets.md`.
- The narration is the pack's voice with the pack's instruction string, one
  read across the series. Never a brighter voice because it was easier to find.

## The look in one paragraph

Flat vector shapes with a cream ink line whose weight varies, fills that stop
just short of the line, paper grain, a soft vignette, and light that behaves:
windows and lamps glow with a restrained bloom, the ground takes a warm shade
near the camera, hills recede in layered ridges, and every surface carries a
little seeded texture. Palette per story, not per film: a village at dusk is
dusty terracotta and slate; a winter pen is hard white with a cold blue shade;
a bedroom at night is navy with one warm lamp. Details in
`references/look.md`.

## Files

```
SKILL.md                  this file: the order of work and the hard rules
assets/fonts/             Noto Sans Display Medium + Bold, and OFL-1.1.txt
assets/sfx/               bed09.py (the generator) + synth.py (its primitives)
assets/audio/             sfx09.mp3, music09.mp3, narr09.mp3: the three layers alone
assets/voice/             schedar-reference-20s.wav: the narrator's own sound
references/film-assets.md the fonts, the bed, the voice, and how to use them exactly
references/look.md        palette, ink, the ten effects, what "expensive" means
references/captions.md    the caption layer: chunking, timing, placement, checks
references/motion.md      one camera, no cuts, float not snap, weight and overlap
references/anatomy.md     people, goats, cats, birds: what makes them read
references/sound.md       the bed: effects, ambience, music, ducking
references/review-gates.md  the sheet, the audit, the two-second pass, delivery
references/pipeline.md    the spec file, the render, the encode, troubleshooting
scripts/render.py         sheet | film | audit | still
scripts/cast_sheet.py     the cast, drawn large, before any beat
scripts/kit/              the engine: canvas, figures, captions, audio, sheet, audit
examples/kite/            a four-beat demo: spec.json + scenes.py
```

## Build a film

```bash
# 1. the cast, large, before anything else
python3 scripts/cast_sheet.py /tmp/cast.png

# 2. the approval sheet: one frame per beat, numbered, from the spec alone
python3 scripts/render.py sheet --spec examples/kite/spec.json

# 3. the film, after the sheet is approved
python3 scripts/render.py film  --spec examples/kite/spec.json

# 4. the audit: samples the finished film, writes audit.md and a 1 fps sheet
python3 scripts/render.py audit --spec examples/kite/spec.json

# one full-size frame while composing a beat
python3 scripts/render.py still --spec examples/kite/spec.json --beat b3 --t 2.5
```

Copy `examples/kite/` to a new folder for a new film. Replace the beats in
`spec.json` and the scene functions in `scenes.py`; the kit keeps the camera,
the captions, the look, the audio, the sheet, the encode and the audit.

Before the first beat, read `references/film-assets.md` and check the assets
load: the fonts at 39 and 52 px, the three layers at the film's length, and
`python3 assets/sfx/bed09.py` printing `events 125` and `clip 0`.

## Working with the person the film is for

- Show a still or a sheet before a render, every time. They will ask for it if
  you do not.
- Name what you think is weak before they find it. The films moved forward on
  honest lists ("beat 6's neck is too heavy, the hall is still empty") far
  faster than on claims that everything was done.
- When they say a picture is wrong, they mean the picture. Do not answer a
  composition note with a caption colour change, a font change or a filter.
- A note about one beat is a note about the system: if the caption crossed a
  figure in beat 10, check every beat for it.
- Keep a change log per version in your report: what changed, what is still
  open, what you did not touch.
