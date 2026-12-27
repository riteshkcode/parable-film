# Sound

The note that started the whole sound system: "where is the sound effect."

## The bed

Three layers, always present:

1. **Ambience per place.** Wind and birds outside; room tone, small objects and
   distant voices inside; the specific air of each location. When the camera
   moves into a new space, the ambience changes with it, not on a cut.
2. **An effect for every visible action**, timed to the frame it happens on: a
   footstep, a cup set down, a page turning, a string snapping, a wing beat, a
   gate shaking, paper, a bell.
3. **A music pad** that follows the environment: one chord bed per place, slow,
   low, no rhythm, no beeps, no stingers. It changes with the space.

`kit/audio.py` synthesises all three: `place(name, seconds)` for ambience and
music, `SFX[name]` for hits, `duck()` for the mix.

**For the film this pack came from, use the real bed instead.**
`assets/sfx/bed09.py` with `assets/sfx/synth.py` is the generator that made the
goats film's sound: its makers, its frequencies, its placements, its ambience
and its mix. `assets/audio/` holds that film's three layers on their own.
`references/film-assets.md` has how to run it and what it should print.
`kit/audio.py` is a small generic set for the demo; it is not that bed.

## The mix

- The voice sits 20-25 dB above the bed. Nothing steps on a word.
- Duck the bed under the voice (sidechain), and keep the duck smooth: a 0.25 s
  envelope follower is enough.
- Never clip. Normalise to -0.2 dBFS at the end.
- No dead air at the top: the first spoken word lands at t = 0 or within
  100 ms. Cut the leading silence from the take, and check the tail the same
  way.
- Nothing is added to fill a pause except the room.

## The voice

- One narrator, one continuous read, the same voice across a series so two films
  read as one body of work.
- Calm storyteller: no performance, no rising game-show energy, short pauses
  between sentences.
- If a line must be regenerated, regenerate the whole take. Twelve separate
  takes joined together sound like twelve people, and that was a rejection.
- Cut the take into line segments for timing, but never re-time them: play the
  segments back to back with no added gap.
- The pack's voice is Schedar on Gemini TTS, with one instruction string used
  word for word on every call. Both, and a 20 s reference of the result, are in
  `references/film-assets.md`. Do not substitute a brighter voice when that one
  is not available; match the reference, or say you cannot.

## The mapping

Deliver the sound map with the film, beat by beat, so it can be checked against
the picture:

| t | place | what moves | effect |
|---|---|---|---|
| 0.0-5.8 | hill at dusk | wind across the grass, kite tail | wind bed, cloth flap |
| 6.9 | hill at dusk | the string parts | snap, then wing beats |
| 12.0-17.8 | hill at dusk | a bird crosses, coat moves | wind gust, distant birds |

A row with an action and no effect is a gap. A row with an effect and no action
is noise.
