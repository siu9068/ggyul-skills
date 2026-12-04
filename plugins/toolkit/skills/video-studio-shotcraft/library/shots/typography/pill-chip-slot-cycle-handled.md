---
id: typography/pill-chip-slot-cycle-handled
name: "Pill Chip Slot Cycle (Handled)"
summary: "On a white background, the sentence \"Your `chip` Handled\" cycles the word inside a dark capsule like a vertical slot reel; the capsule width interpolates smoothly from pre-measured text widths so the words on either side are pushed apart and pulled back naturally, with gray ghost items at 13% opacity peeking out above and below the capsule."
use: "Selling-point lines of the form \"we handle ___ for you\"; a one-sentence wrap-up for a SaaS feature list; a key-visual beat in a light-background brand film."
duration: "About 5.0s (150f@30fps: rest, then 3 switches at 0.25/0.47/0.69, then tail rest)"
energy: 3
tags: [word-slot, capsule, slot-reel, sentence, light-background]
---

> Energy: three steady beats; the width stretch is the only continuous motion.

## Intent
Word-slot cycling comes in two schools: make the sentence dodge the change (a fixed-width reel), or make the sentence **accept**
the change (the capsule widens and pushes the words on either side apart). This card is the second school. The cost is that the width
must be computed exactly. The payoff is a sentence that reads as alive: "Your" and "Handled" get pushed around, and the viewer feels that the word
inside the capsule has weight. The gray ghost items peeking above and below are the second marker: they state plainly "this is a
list that scrolls", so the viewer expects another word to come.

## Motion essentials
- Width pre-measurement: during setup, measure each word's `offsetWidth` with a hidden `<span>`, add 74px of padding to each,
  and store the result as `widths[]` (with a `o.w.length·13` fallback in case nothing is mounted to measure during setup)
- The position value `pos` is accumulated from 3 windows: switch points `[0.25, 0.47, 0.69]`, each window 0.12
  (≈18f), easing `E.inOutCubic`. **Both ends ease**, matching "the reel starts and settles"
- The inner column `colIn` moves vertically by `-pos·48`px (row height 48 = capsule height); capsule width is
  `lerp(frac, widths[ci], widths[ci+1])`. Because it **interpolates within the frame**, the stretch is continuous, and
  the `flex:none` words on both sides are pushed apart naturally by the flex layout
- The ghost items sit outside the capsule (inside chipWrap) at -38px above / 58px below, take the previous and next neighbor text of `near = round(pos)`,
  and drift with the scroll by `(pos-near)·48·0.5` (**half-speed parallax**, half as fast as the word inside
  the capsule, so they read as "the outer ring")
- Ghost item opacity is `0.13 · (0.4 + settle·0.6)`, with `settle = 1 - min(1, |pos-near|·3)`:
  fainter mid-scroll, clearest when settled
- Each row is a two-part structure of emoji + word (emoji 18px, word 700 22px white),
  capsule `#1a1c24` fill + `0 8px 24px rgba(20,22,40,.22)` shadow + `overflow:hidden`

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Word list | 4 words + emoji (Shots/Camera/Sound/Renders: the shots, camera moves, sound effects, and renders that video-shotcraft handles), 3 switches | The difference in word length sets how the push-apart reads: in the demo the shortest is 5 letters and the longest 7; with a >2x difference the capsule jumps too hard and the sentence's center of gravity swings left and right |
| Switch points | `[0.25, 0.47, 0.69]`, window 0.12 (≈18f) | About 0.10 (≈15f) of rest between segments for reading the word; the rest before 0.25 at the start lets the viewer recognize the sentence pattern first |
| Easing | `E.inOutCubic` | Easing at both ends is what makes it read as a reel starting and stopping; outCubic (ease at the end only) reads as flung upward, and the capsule width jumps along with it |
| Capsule | Height 48px, radius 99, `#1a1c24`, width = text width + 74 | +74 is the left/right padding + emoji slot; <50 and the word hugs the edge, >100 and the capsule fattens into a button |
| Ghost items | -38 above / 58px below, base opacity 0.13 | 0.13 is the sweet spot of "visible but not competing"; >0.25 reads as three parallel lines of text, not ghosts; remove them and the list hint is gone |
| Ghost parallax | `(pos-near)·48·0.5` (half speed) | Half speed is where the depth of "the outer ring is farther away" comes from; at the same speed the three rows slide as one block and the ghosts lose their point |
| Sentence type size | Sides 30px/800, inside capsule 22px/700 | Smaller inside the capsule than the sentence is the correct hierarchy (the badge attaches to the sentence); equal or larger reads as two titles fighting |
| Colors | Background `#fbfbfd`, sentence `#15171d`, white text in capsule | Light background + a single dark block is this card's identity; a dark-background version makes the capsule disappear and needs a full recolor |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- **Width comes from measuring `offsetWidth` at setup**: if the font has not finished loading, you measure the fallback font's
  width and the capsule comes out too narrow or too wide. When porting, make sure the webfont is ready before measuring, or switch to
  offscreen canvas `measureText`; the `length·13` fallback only guarantees no crash, not accuracy
- Keep the word length difference within 2x: adaptive width is this card's selling point and also its risk.
  5 to 8 letters (e.g. `Sales` to `Workflow`) is already the acceptable upper limit; anything larger and the two sides of the sentence swing distractingly
- The words on both sides must be `flex:none`: otherwise flex compresses them instead of moving them,
  and "pushed apart" becomes "squashed text"
- The ghost item text takes the neighbors of `round(pos)`, so at the exact middle of a switch (pos=x.5) the
  **text jumps once**. It happens while `settle` has pushed it to its faintest and is basically invisible; but if you raise the
  opacity to 0.25+, the jump shows
- Emoji glyph widths differ across platforms (especially `⚙️` with its variation selector), so the measured width
  drifts by a few pixels; in production, swap in the project's own monochrome icons instead of relying on system emoji
- Division of labor with vertical-word-roll-blur-cycle: that card has fixed width, bare words, and drum blur
  (the word is part of the sentence); this card has adaptive width, a dark capsule, and ghost items (the word is a badge).
  Keep only one per film. For sound, the three settles are three rhythm points: pair them with a light toggle/capsule-snap sound,
  alternating two samples on rapid repeats; see sound-design.md for the rules

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/pill-chip-slot-cycle-handled/
(PillChipSlotCycleHandled.tsx)
