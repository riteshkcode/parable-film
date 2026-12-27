# parable-film

![The demo film's four beats on one numbered sheet](examples/kite/out/demo-sheet.png)

*The demo film as one numbered sheet: the hill at dusk, the string snapping, the empty hill, the newspaper kite in the morning.*

![The finished film sampled at one frame per second](examples/kite/out/demo-audit-sheet.png)

*The finished film sampled at one frame per second: twenty-four frames, one place, one camera, no cuts.*

![The audit sheet from the spec run](examples/kite/out/spec-audit-sheet.png)

*The same audit run again from `spec.json`: the same twenty-four samples, the check that has to pass before delivery.*

[The demo film itself](examples/kite/out/demo.mp4) is 24 s of mp4. GitHub does not play it inline, so click through to download and watch it.

An agent skill for making narrated 9:16 story films: a script in, a finished
film out, in a flat hand-inked vector look with short captions, one continuous
camera and full sound design.

Built from three films made and corrected in production (a village parable, an
orchard fable, a goat in a pen), so the rules are the ones that survived real
review rather than the ones that sounded good.

## What is in here

```
SKILL.md                  the order of work and the hard rules: read this first
assets/fonts/             Noto Sans Display Medium + Bold and their OFL-1.1 licence
assets/sfx/               bed09.py, the generator, and synth.py, its primitives
assets/audio/             sfx09, music09, narr09: the three layers of the bed alone
assets/voice/             schedar-reference-20s.wav: the narrator
references/film-assets.md the real assets: type spec, the bed, the voice, exactly
references/look.md        palette, ink, light, the ten effects, what gets rejected
references/captions.md    2-3 word cards, timing from the voice, the empty band
references/motion.md      one camera, no cuts, float not snap, weight, overlap
references/anatomy.md     people, goats, cats, birds, and the no-detached-limbs rules
references/sound.md       ambience, an effect per action, music, ducking
references/review-gates.md  cast, sheet, audit, delivery: what each gate checks
references/pipeline.md    the spec file, the engine, the render, troubleshooting
scripts/                  the engine and the four commands
examples/kite/            a four-beat demo film you can run as-is
```

The type, the sound and the voice are not described in this skill, they are
shipped in it: two font weights under the SIL Open Font License (keep
`assets/fonts/OFL-1.1.txt` with them wherever the folder goes), the Python that
generates every sound in the bed, the three audio layers on their own, and a
twenty-second reference of the narrator. `references/film-assets.md` is the file
to read before the first beat.

## Install

Drop the whole folder where your assistant loads skills from. For Claude Code:

```bash
cp -r parable-film ~/.claude/skills/parable-film
```

For any other agent, point it at `SKILL.md` and keep the folder structure: the
paths in the skill are relative to it.

Requirements: Python 3.9+ with Pillow and numpy, and ffmpeg on PATH. The
caption face ships in `assets/fonts/`; the kit falls back to DejaVu Sans only if
that file is missing, and a film set in the fallback is not this film.

## Try it

```bash
cd ~/.claude/skills/parable-film
python3 scripts/cast_sheet.py /tmp/cast.png
python3 scripts/render.py sheet --spec examples/kite/spec.json
python3 scripts/render.py film  --spec examples/kite/spec.json --fps 20
python3 scripts/render.py audit --spec examples/kite/spec.json
```

The demo is four beats, about 24 seconds, no narration (beat lengths come from
the script's own pace). Add a wav per beat and the film takes the voice's real
length instead.

## Make your own

1. Copy `examples/kite/` to `films/<your-film>/`.
2. Put the script's lines in `spec.json`, one beat each, with a place, a light
   and one physical action per beat.
3. Draw each beat in `scenes.py` with the kit's primitives.
4. Run the sheet, get it approved, then the film, then the audit.

The skill's whole point is the order: sheet before render, audit before
delivery, and never a caption that rides the camera.

## Versions

**v1.1** brings the film's own assets inside the pack, so the type, the bed and
the voice are the ones the film used rather than descriptions of them.

- New `assets/`: both Noto Sans Display weights with `OFL-1.1.txt`, `bed09.py`
  and `synth.py`, the three rendered audio layers, and a 20 s voice reference.
- New `references/film-assets.md`: the caption and label spec, how to run the
  generator, the voice engine and its exact instruction string, and how to
  match the voice when the engine does not have it.
- `render.py` now defaults to the bundled Medium face at 39 px, falling back to
  DejaVu Sans only when the file is gone.
- `bed09.py` ships with its paths made portable: it runs from `assets/sfx/` and
  writes to `assets/sfx/build/`. Nothing else in the code changed.
- `SKILL.md`, `README.md`, `references/sound.md`, `references/captions.md` and
  `references/pipeline.md` now point at the assets and say the licence file
  travels with the fonts.

**v1** the pipeline, the references and the demo film.
