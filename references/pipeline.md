# Pipeline

The engine draws frames in Python with Pillow, pipes them into ffmpeg, and
audits the encoded file. One spec file and one scenes file per film.

## Requirements

- Python 3.9+ with Pillow and numpy
- ffmpeg and ffprobe on PATH
- The bundled caption face: `assets/fonts/NotoSansDisplay-Medium.ttf`, set
  through `font` and `caption_size` in the spec. `render.py` uses it by default
  and falls back to DejaVu Sans only when the file is missing, which is a
  defect, not a choice. See `references/film-assets.md`.

## A film is two files

```
myfilm/
  spec.json      the beats: line, place, palette, camera, captions, sound
  scenes.py      one function per beat, drawn in world coordinates
```

Copy `examples/kite/` and replace the contents.

### spec.json

```json
{
  "title": "The Kite",
  "fps": 30,
  "caption_size": 50,
  "palette_name": "dusk_warm",
  "beats": [
    {
      "id": "b1",
      "scene": "kite:b1",
      "palette": "dusk_warm",
      "line": "A boy flew his kite on the hill above the village.",
      "narration": "vo/b1.wav",
      "camera": [[0, 540, 960, 1.0], [5.8, 610, 1009, 1.12]],
      "place": "hill_dusk",
      "sfx": [{"t": 0.0, "name": "wind", "gain": 0.5, "dur": 6.0}],
      "action_at": {"0": "the boy leans back, the kite pulls", "2": "a bird crosses"}
    }
  ]
}
```

- `line` is the script's line, verbatim. Captions are cut from it.
- `narration` is optional. With it, the beat lasts the wav's real length. Without
  it, the beat is the line at 2.0 words/second, which is the pace the finished
  films measured.
- `camera` keys are `[time, centre_x, centre_y, zoom]`. Use
  `canvas.camera_cy(zoom)` for `centre_y`: it puts the floor line at about 72%
  and keeps the caption band on the near ground.
- `captions` may be `"auto"` (default) or an explicit list of
  `[text, start, end]` when you need to hand-place a card.
- `action_at` is the two-second worksheet: what is physically happening, keyed
  by beat-local seconds. The audit prints it as a table.

### scenes.py

```python
from kit import canvas, figures

def b1(fr, pal, t, beat):
    canvas.sky(fr, pal, t)
    canvas.hills(fr, pal, t=t)
    canvas.ground(fr, pal, t)
    figures.person(fr, pal, 470, 1360, h=380, facing=1, arm_r=(0.9, -0.5))

SCENES = {"kite:b1": b1}
```

- `t` is seconds inside the beat; animate everything from it.
- Draw in world coordinates: the artboard is 1080x1920, floor line 1420.
- Compose against `fr.band_top_world()` so nothing meaningful lands in the
  caption band at any camera position in the beat.
- The kit applies the camera, the caption layer, the bloom, the grain and the
  vignette. The scene draws the set, the figures and the light.

## The engine

| Module | What it owns |
|---|---|
| `canvas` | artboard, camera, palettes, ink shapes, sky, hills, ground, houses, fences, gates, bloom, grain |
| `figures` | person, goat, cat, bird: joint chains, poses, contact shadows |
| `captions` | 2-3 word chunking, syllable timing, width checks, screen-space draw |
| `audio` | synthesised ambience, effects, music pad, ducking, wav read/write, voiced spans |
| `timing` | beat length from a wav or from the words |
| `encode` | raw frames into ffmpeg, web encode, probe |
| `sheet` | the numbered approval sheet |
| `audit` | 1 fps sample, dead region, margins, caption lock, busy band, worksheet |

## Rendering

```bash
python3 render.py sheet --spec spec.json     # approval sheet, no video
python3 render.py film  --spec spec.json     # the film
python3 render.py audit --spec spec.json     # audit.md + 1 fps contact sheet
python3 render.py still --spec spec.json --beat b2 --t 3.4
```

`--fps 30` for delivery. `--preset veryfast --crf 21` for drafts: a 1080x1920
frame takes about 0.15-0.25 s to draw in pure Pillow, so a 2 minute film at
30 fps is 3600 frames: render drafts at 16-20 fps, and the master at 30.

If a render is long, say so in one line when it starts and deliver when it ends.
Do not sit silent for an hour.

## Performance notes

- Cache gradients and the caption font. Opening a font per frame, or rebuilding
  a full-frame gradient per frame, doubles the render time.
- Do all moving-average filters with a cumulative sum: convolving a 0.25 s
  kernel over a whole film is billions of operations.
- Draw at 1080x1920 once. Do not render at half size and upscale: the ink line
  is the look.

## Troubleshooting

| Symptom | Cause |
|---|---|
| Every frame black in the sheet | a scene layer raised an exception mid-draw, or a fill colour is None; open the PNG before sending |
| Caption drifts inside one beat | it is drawn before the camera transform is released |
| Caption over an object in one beat only | the camera in that beat pushes the set into the band; re-compose against `band_top_world()` |
| A dark strip at a frame edge | the set's background rectangle is smaller than the frame or offset |
| A ghost duplicate of a prop | the same draw call runs twice in the beat function |
| Figures tilt and float | a pose is being interpolated between incompatible states; snap the pose at the landing frame |
| Film looks like a slide show | the scene is static: give every beat a camera move and a secondary motion |
| Captions hard to read on one set | the near ground has no shade; add the set's own gradient, never a scrim |

## The delivery page

People cannot play a Drive link on a phone ("video can't be played" is a real
report), so the film goes out as a page that plays in the browser, with the
original file behind a download link.

`delivery/index.html` is that page: a phone-width video element with a poster,
the title, and a download button. To use it:

1. Put the master `film.mp4` and a `poster.jpg` (any full frame) beside
   `index.html`.
2. Publish the folder as a **private** page on whatever host your platform
   offers, and take the link it returns.
3. Open the link yourself, on a phone-sized window, and confirm the video plays
   and the download works before sending it.

The audience stays private: the page is for the person the film is for, not a
public post.

## What to hand over

The film, the beat sheet, the audit report, the sound map, and the honest list
of what is weak. Plus the two source files, so the film can be re-rendered after
a note without rebuilding the world.
