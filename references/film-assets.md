# The film's own assets

`assets/` holds the real thing, not a description of it: the two font files the
type was set in, the code that generated every sound, the three rendered audio
layers, and twenty seconds of the voice. A film built from these sounds and
reads like the film they came from. A film built from "something similar" does
not, and that difference is what people notice first.

Everything here is from one shipped film: the goat in the pen, 1080x1920,
165.48 s, twelve beats.

## What is in assets/

| path | what it is |
|---|---|
| `assets/fonts/NotoSansDisplay-Medium.ttf` | weight 500: every caption in the film |
| `assets/fonts/NotoSansDisplay-Bold.ttf` | weight 700: the one screen label |
| `assets/fonts/OFL-1.1.txt` | the SIL Open Font License both fonts travel under |
| `assets/sfx/synth.py` | the synthesis primitives, numpy only |
| `assets/sfx/bed09.py` | the generator: every sound and every placement in the film |
| `assets/audio/sfx09.mp3` | the effect layer on its own, 165.48 s, 48 kHz stereo |
| `assets/audio/music09.mp3` | the chord bed on its own |
| `assets/audio/narr09.mp3` | the voice on its own, dry |
| `assets/voice/schedar-reference-20s.wav` | 20.60 s of that voice, 24 kHz mono, nothing under it |

Treat that table as the film's whole palette. If a sound is not in `bed09.py`,
it is not in this film, and adding one changes the film.

## Type

The captions, exactly as the film rendered them (canvas 2D spec, and the same
numbers in Pillow):

- family **Noto Sans Display**, weight **500**, size **39 px**
- fill **`#F5EDDF`** (the cream ink, not white)
- centred on the full width, x = 540, baseline **y = 1441**
- shadow `rgba(0,0,0,0.5)`, blur 12, offset y 2

The one screen label in the film, in beat 9:

- family **Noto Sans Display**, weight **700**, size **52 px**
- fill **`#23232A`**, outline `rgba(236,238,240,0.85)`
- left aligned at x = 96, baseline y = 300

A film gets at most one label, and the label names the thing the film is about.
It is not a title, not a chapter heading, and it never repeats.

### Wiring the fonts into the kit

`spec.json`:

```json
"font": "assets/fonts/NotoSansDisplay-Medium.ttf",
"caption_size": 39,
```

and the palette's `ink` set to `#F5EDDF`. `kit/captions.py` draws the card in
`pal["ink"]`, which is why the colour lives in the palette and not in the
caption call. `render.py` already defaults to the bundled Medium file when the
spec names no font.

The film's caption also carried a soft drop shadow, and `captions.draw()` does
not draw one. To get it verbatim, render the card twice on the frame: once in
black at 50% alpha, offset down 2 px and blurred with a 12 px Gaussian, then
the cream card on top at the same baseline. On a dark set the shadow is what
keeps the cream from looking cut out.

Never substitute the face. Not DejaVu, not Inter, not the system sans, and not
50 px because it was the old default. At 39 px a three word card measures
around 240 to 300 px, well inside the 864 px safe width, so a card that does
not fit means the card has too many words, not that the type is too big.

### The licence travels with the fonts

Both files are under the **SIL Open Font License 1.1**. Copyright 2010,
2012-2020 Google Inc.; 2015-2020 Google LLC. Upstream
`https://github.com/googlei18n/noto-fonts`; these two copies came from the
Debian package `fonts-noto-core`, dated 2020-12-26.

The OFL allows embedding, bundling and redistribution with software, including
commercial work, on two conditions: the licence text travels with the font, and
the font is not sold on its own. So `OFL-1.1.txt` stays in `assets/fonts/`
beside the two `.ttf` files, and it goes along in any copy of this skill you
hand to someone else, any zip, any fork, any install. Do not delete it to save
a few kilobytes. No attribution line is required inside the film itself.

## Sound: generated, never licensed

There is no sample library, no stock pack and no DAW preset anywhere in this
film. Every sound is oscillators, filtered noise and envelopes, built at 48 kHz
stereo in Python. That is not a shortcut, it is the reason the bed sits exactly
where the picture needs it and why there is nothing to licence, clear or credit.

To rebuild the bed from the pack:

```bash
# the generator reads wav through the stdlib, so make the wav from the shipped layer
ffmpeg -y -i assets/audio/narr09.mp3 assets/audio/narr09.wav

python3 assets/sfx/bed09.py
```

It needs numpy, and `synth.py` sitting beside it, which it is. It takes about
five seconds and writes `sfx09.wav`, `music09.wav`, `mix09.wav` and
`events09.json` into `assets/sfx/build/`. On the shipped code it prints:

```
events 125 dur 165.48
peak sfx 0.381 music 0.17 mix 0.89 clip 0
rms voice -20.8 sfx -36.0 music -43.5 mix -21.6
```

Those are the numbers to expect. A run that prints a different event count, or
a clip count above zero, is not this film's bed.

### The makers

Each sound is a function. Call it, then place it at the frame it happens on.

- `hoof` = a 25 ms tick at 1.3 kHz, a 100 ms thud at 155/78 Hz, a short
  rustle. `hoofrun` lays a run of them with alternating weight and a pan sweep.
- `woodhit` = thud at 130/58 Hz, band passed noise 260 to 2800 Hz, and two
  resonant modes at 92 and 187 Hz. This is a skull meeting a gate.
- `gateRattle` = six decaying ticks from 900 to 1550 Hz plus band passed noise.
- `hinge` = a swept sine 95 to 150 Hz with slow and fast wobble (2.4 and
  6.1 Hz) plus band passed noise 380 to 2600 Hz.
- `groan` = low wooden flex at 68 Hz with a 1.7 Hz bend.
- `bleat` = 430 to 520 Hz, 7.5 Hz vibrato, a formant and a noise breath.
- `voiceLow` = a low voiced murmur, four harmonics band passed 180 to 1600 Hz
  with a 2.6 Hz amplitude wobble. This is the people in the hall, and her
  answer in beat 6.
- `breath`, `rustle`, `settle`, `step`, `snowHiss`, and from `synth.py`:
  `tick`, `thud`, `noise`, `bp`/`lp`/`hp`, `env`, `wind`, `paper`, `pluck`,
  `pad_chord`, `whoosh`, `cricket`, `buzz`, `bird_chirp`, `murmur`, `glass`,
  `scrape`, `clank`, `fade`.

The frequencies and durations above are the film's sound. Keep them. A hoof at
a different pitch is a different animal.

### Placement

`ev(t, beat, action, sound, gain, pan)` places one sound at one film time and
records the row for the sound map. `pan` runs -0.5 (left) to 0.5 (right).

The film's density is about ten events per beat, one per visible action, and
nothing for a still frame. Beat 2 is the tightest: four runs at the gate, each
a hoofrun, a woodhit at 0.46, a gate rattle 30 ms later at 0.26, and a
throw-back. The 30 ms between the hit and the rattle is what makes it read as
two objects, the head and the gate, instead of one loud bang.

### Ambience

One bed per place, crossfaded on the beat envelope (`beat_env`), never cut.
The film's places, in order: night pen air with crickets thinning as it gets
colder, daylight pen with birds, grey afternoon, snow wind plus hiss, a hall
with low room tone and a fluorescent buzz every 1.55 s, and dawn birds.

### Music

One sustained chord per beat, held under the whole beat, no percussion, no
rhythm, no stingers. The chords are listed at the bottom of `bed09.py` (beat 1
is A2/E3/A3 at 110, 164.81 and 220 Hz). There is exactly one melodic accent in
the film: a plucked 392 Hz note at 9:13.30, on the line "the name for it".

### The mix, and the numbers behind it

The bed ducks under the voice from the voice's own RMS: a 20 ms window, a
one pole follower with a 0.06 s constant, `k = 40`, and a floor of 0.28 so the
bed never disappears. Then effects x1.45, music x0.9, voice x1.0, and the peak
brought to 0.89.

Measured on the shipped mix: voice -20.8 dBFS RMS, effects -36.0, music -43.5.
The voice sits 15 dB over the effects and 23 dB over the music. Keep those
relationships on a new film even when the absolute levels differ: nothing steps
on a word, and the bed is still audible between lines.

`kit/audio.py` is a small generic set written for the demo film. It is not this
bed. When a film has to sound like this one, build it from `bed09.py`'s makers
and placements, not from the kit's defaults and not from a library.

## Voice

Engine: **Gemini TTS**. Voice: **Schedar**. One call per beat, the beat's line
as the whole transcript, no audio tags, no SSML.

The delivery instruction, verbatim, identical on all twelve calls:

> A calm, low storyteller reading a fable. Unhurried and even, warm, with quiet
> gravity. Plain speech, no broadcast cheer, no rising sing-song at the ends of
> lines.

Do not reword it between beats and do not "improve" it per line. The twelve
beats have to sound like one read, and the instruction is what holds them
together.

After the call: 24 kHz mono WAV per beat, resampled to 48 kHz and gain matched
into the mix. The narration is the twelve files butt joined in beat order with
no silence added, and each beat's length in the film is its wav's own length.
Never re-time a segment and never insert a gap to make a beat fit.

### The reference wav is a line from the film, not a neutral read

`assets/voice/schedar-reference-20s.wav` is beat 8's narration line exactly as
the engine returned it: 20.60 s, 24 kHz mono, the longest of the twelve. It is
an excerpt of the film's own narration. It is not a fresh neutral read, because
the tool that makes one (`speak`) is main-agent only and this pack was put
together by a task agent, so no neutral take was made.

Use it as the voice's fingerprint, not as a script. Measured on it: median
fundamental around 122 Hz, mostly between 95 and 200 Hz, 68% of the 20.6 s
voiced, sentence gaps of 0.6 to 1.0 s, peak at full scale.

What to listen for: a low, forward, unhurried narrator; flat sentence endings;
soft consonants; no smile, no lilt, no rising tail.

### Making a neutral read

This is the call that produces one on the same engine, with the same voice and
the same instruction:

```bash
tools speak --voice Schedar \
  --instructions 'A calm, low storyteller reading a fable. Unhurried and even, warm, with quiet gravity. Plain speech, no broadcast cheer, no rising sing-song at the ends of lines.' \
  --json --text-stdin <<'TXT' > /tmp/ref.json
This is a plain reading, at an even pace, with nothing under it.
TXT
jq -r '.audio.file_path' /tmp/ref.json
```

`speak` is main-agent only. A task agent asks its main agent to run it and
brings back the file.

### When your engine has no Schedar

It probably does not: Schedar is one voice on one engine. Do not reach for the
brightest, most confident voice in the list, and do not reach for a presenter
or an ad read. That is the failure this section exists to prevent: the film
stays right and the voice makes it sound like a different series.

Instead:

1. Put the instruction string above, word for word, into the engine's style or
   prompt field. Most of the delivery lives there, not in the voice name.
2. Pick the lowest, calmest narrator the engine has. Prefer low pitch and slow
   attack over warmth, and prefer plain over expressive.
3. Generate the neutral line, then A/B it against the reference wav on three
   things: pitch (aim for a median near 120 Hz), pace (unhurried, with 0.6 to
   1.0 s between sentences), and endings (flat, no rise).
4. If nothing gets close on register and evenness, say so and stop. A film with
   the wrong voice is a worse outcome than a film delivered a day later, and a
   voice recast mid series breaks the one thing a series has.

Once you have chosen a voice, keep it for every film in the series, and keep
the instruction string unchanged.

## Check the assets before you build

```bash
# both fonts load at the film's sizes
python3 -c "from PIL import ImageFont as F; \
print(F.truetype('assets/fonts/NotoSansDisplay-Medium.ttf',39).getbbox('the name for it')); \
print(F.truetype('assets/fonts/NotoSansDisplay-Bold.ttf',52).getbbox('learned helplessness'))"

# the layers are the film's length, the voice reference is 20.60 s
ffprobe -v error -show_entries format=duration -of csv=p=0 assets/audio/sfx09.mp3
ffprobe -v error -show_entries format=duration -of csv=p=0 assets/voice/schedar-reference-20s.wav

# the generator reproduces the bed
ffmpeg -y -i assets/audio/narr09.mp3 assets/audio/narr09.wav
python3 assets/sfx/bed09.py     # expect: events 125 dur 165.48, clip 0
```

If a caption at 39 px Medium does not fit 864 px, the card is too long. If the
generator prints a different event count, you are not running this film's code.
