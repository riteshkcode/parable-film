# Review gates

Four gates. Each one exists because a film went out without it and came back.

## Gate 1 - the cast

Draw each character large, on its own ground, labelled. Look at it at full size.
Anything that reads as a mannequin, a stick, a mitten, a blob gets fixed here.

Report: one line per character, what reads and what does not.

## Gate 2 - the visual sheet

**One frame per beat, numbered, in story order, before any film is rendered.**

- Every frame full size, in the look, with all effects in, composed for the
  caption band.
- Numbered so a note can be as short as "beat 6".
- Three columns, tall rather than shrinking the frames, so the detail is legible
  on a phone.
- Sent with an honest list: what changed, what is still weak, what you did not
  touch.

The film is not rendered until this is approved. A wrong look caught here costs
one image; caught after a render it costs the render.

`python3 scripts/render.py sheet --spec <spec>` writes the sheet from the spec
alone, without encoding any video.

## Gate 3 - the audit on the finished film

The sheet shows one frame per beat, so it can never show a pose that breaks
between frames, an element that drifts in from an edge, or a caption that moves
inside a beat. The audit samples **the film itself**.

### 3a. The 1 fps pass

Extract every frame at one frame per second and read them, all of them. Write
down every frame where something:

- floats (no ground contact, no shadow),
- detaches (a limb without a body),
- drifts in from an edge (a panel, a letter, a hand),
- sits in mid-air tilted, or is cut by the frame edge,
- leaves a region of the frame as one flat fill,
- puts something behind the caption.

If the list is not empty, fix it and sample again. Deliver with the list.

### 3b. The caption measurement

Inside every beat, measure the caption's ink on at least three frames:

- the bounding-box centre must be identical (within a couple of px),
- the width must be inside 80% of the frame,
- the rows must be inside the band,
- nothing meaningful may sit behind the words.

`scripts/kit/audit.py` does this and prints the numbers per beat.

### 3c. The two-second action pass

Walk the film in two-second steps. For each row write what is physically
happening on screen and what is being said. Any row that reads "caption only",
"camera drift only" or nothing gets rebuilt.

The spec's `action_at` field is where this is declared, and the audit prints the
worksheet as a table with a blank column for you to confirm each row.

### 3d. The eye pass

Watch the whole film once, at normal speed, on a phone-sized window. Then watch
it again looking only at one thing at a time: feet on the ground, hands
attached, the caption band, the edges. This is where you catch what the numbers
cannot.

## Gate 4 - delivery

- **A private File page with in-browser playback**, plus the original file for
  download. Not a Drive link: people cannot play Drive video on a phone
  ("video can't be played" was a real report).
- Check the page yourself before sending it: open it, confirm the video plays
  in the browser, confirm the download works.
- Send with the beat sheet, the film's length, the voice used, the sound map,
  and the honest list of what is still weak.
- If the file is too big for a chat attachment, the page carries it; do not
  send a compressed copy as the deliverable.

## Reporting a pass

Every report, in this shape:

1. What changed, beat by beat.
2. What the audit found, and what you did about it.
3. What is still weak (your own list, before they write theirs).
4. What you did not touch (audio, captions, timing) so nothing is assumed.
