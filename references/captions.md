# Captions

The caption layer is where a film is most often caught. Every rule here came
from a rejected frame.

## The words

- The script's words, in order, verbatim. Never paraphrase, never summarise.
- Two or three words on screen at a time. Never one word alone (a lone "first"
  sitting for a second and a half reads as a mistake), never four.
- Never end a card mid-clause or on a comma. Where a sentence is long, break it
  at a full stop or a natural breath, and carry the rest onto the next card.
- If a card cannot fit the width, use fewer words in it. Never shrink the type
  to make a long card fit.

## The timing

- A card appears on its **first spoken word**. A card whose first word has not
  been said yet is the defect; a card showing its own later words a moment early
  is normal captioning.
- Speech arrives in phrases, not words: word boundaries inside a phrase cannot
  be found from silence. So distribute a phrase's words across its span by
  syllables, and start each card at the time of its first word.
- No card outlives the moment it names. When the beat cuts, the card goes.

`kit/captions.py` does this: `chunk(line, t0, t1, segments)` where `segments`
are the voiced spans of the narration (from an RMS envelope, see
`kit/audio.voiced_segments`). It returns cards with `text`, `start`, `end`.

## The placement

- One line, always. Wrapped text is a defect.
- Centred on the full 1080 width, in the same band in every beat: ink rows
  1402-1445, baseline 1441. Nothing below 1536.
- The type is the pack's face: Noto Sans Display, weight 500, 39 px, cream
  `#F5EDDF`, with a soft drop shadow. `assets/fonts/NotoSansDisplay-Medium.ttf`
  ships with the skill; set `font` and `caption_size` in the spec. The exact
  numbers, the one screen label's spec and the shadow are in
  `references/film-assets.md`. Never leave a film on the fallback font.
- The ink must sit inside 80% of the width (864 px) with margin at both ends.
- Plain text on the picture. No panel, no bar, no scrim, no darkening, no
  outline. A scrim was added once and rejected outright.
- Colour is the palette's ink. It is not a per-beat choice: if the caption is
  hard to read, fix the set, not the caption.

## The band is composed, not painted

The band is a screen-space region, so it must be empty of anything that carries
meaning **at every camera position inside the beat**, not just on the frame you
checked.

- Compose the shot so the nearest animal, fence rail, trough, counter or prop
  sits above the band. Raise the camera, move the animals in, lift the set.
- The floor line lands about 72% down, so the band falls on the near ground.
  Use `canvas.camera_cy(zoom)` to place the camera and
  `Frame.band_top_world()` to place objects against the band.
- If the band sits on something pale, give the near ground its own shade
  gradient (the set's tone falling away). Never darken behind the text.
- Captions never sit on top of an object: a cherry under the word "tenth", a
  door behind the line, a goat's back behind the words — all rejected.

## Draw it in screen space

The caption is drawn after the camera transform is released, on the frame, not
on the artwork. A caption that drifts or clips inside a beat is riding the
camera. It happens most in the beat with the biggest zoom, which is why the
check must sample several frames inside every beat, not one.

## The checks before you send

1. Every card is 2-3 words, one line, inside 864 px.
2. Every card's first word is the next word of the line after the previous
   card's last word: no skips, no repeats, no paraphrase.
3. For each beat, measure the caption's ink on at least three frames. The
   bounding box centre must be identical (within a couple of px) at all of them.
4. Scan every frame for anything meaningful inside rows 1402-1445.
5. Read the cards against the audio: at time T the card on screen must contain
   the words being spoken at T.

`scripts/kit/audit.py` automates 3 and 4 and flags a busy band.
