---
id: interaction/chip-grid-single-select-blackout
name: Chip grid single-select blackout
summary: Five option chips in a centered 3+2 layout fade in one by one. On the select frame, one gray press frame is inserted first, then within a few frames the fill turns ink black, the text turns white, and the chip does a very light 1 to 1.04 to 1 bounce; the other chips fade to 18% with their positions locked. Then the rest go to zero, the black chip moves up and narrows, and a settled price rises below.
use: Interaction demos of single-select, plan, or tier choice; cause-and-effect shots of "what happens after you pick it"; price or parameter checkout chains.
duration: "about 5.5s (165f@30fps)"
energy: 2
tags: [interaction, single-select, chips, pricing, state-change, ui]
---

> Energy: Medium-low (the only hit is that one gray flash frame; everything else is winding down)

## Intent
One gray flash frame + three frames of inversion to black splits a real UI's two-level
`:active → :selected` state into separate beats. The viewer sees "finger pressed" then
"system confirmed", rather than one gradient. The other chips drop to 18% and **never move position**:
once they reflow, the viewer thinks the page refreshed, and the meaning of "single select" is lost.

## Motion essentials
- 5 chips in two centered rows of 3+2 (1080p native: height 96, corner radius 48, gap 22, 36px text, fixed widths
  346/364/476/236/330), rising snappy from 8f at 3f intervals; the eyebrow above + 84px question arrive first.
- The cursor moves from the lower right along a swift arc to the target chip over 26-54f (causal preview), and
  presses at 56f.
- **1-frame press gray flash**: only the single frame FS=56, an `rgba(120,128,146,.5)` overlay.
- **Inversion to black**: 57 to 62f linear (5 frames) drives the background white to ink black `#0b1020`, the
  outline, and the text ink to white; at the same time ✓ grows from 0 width.
- **Press bounce**: `sc = 1 + sin(pr·π)*0.04`, pr runs 57 to 66f. The sine guarantees both start and end land
  exactly on 1.
- **Demoting the rest**: 57 to 66f outQuad brings opacity down to 18%, `transform` is always `none`.
- Hero light: after the inversion, a very faint cobalt floor glow lights under the chip (given only to the hero,
  once); the shadow deepens and grows as it lifts.
- **Wind-down**: from 101f (≈1.5s after selection) the rest go to zero over 9f; the black chip moves up 18f smooth
  to y=330, scale to 0.88, and recenters horizontally (geometry computed from the fixed widths, not measured at
  runtime); the question moves up and fades out at the same time to make room.
- Checkout: 108f the original price $42.00 rises, then 118f a strike line crosses it out and it fades to gray, from
  116f the current price $34.44 rises character by character (180px), then 128f a cobalt
  「Save 18% · billed $413.28 yearly」 pops out with overshoot; 134-165f hold.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Entrance | from 8f, 3f interval, 16f snappy each | All 5 chips laid out within 1s, leaving time for the select segment |
| Select moment | FS = 56f (about 1/3 of the film) | Front part to read the question, back part to see the result; earlier than 40f and viewers have not finished reading the options |
| Gray flash | 1 frame, rgba(120,128,146,.5) | **Exactly one frame**: 2 or more frames reads as hover highlight, not a press |
| Inversion to black | 57 to 62f linear (5f) | linear is deliberate: adding ease gives "turning black" a sense of process, too soft |
| Press bounce | 1 + sin(pr·π)·0.04, over 9f | 0.04 is very light; at 0.1 it becomes a bouncy button and steals the scene |
| Demoting the rest | down to 18%, position transform:none | **Position lock is the crux**: still in place at 18% reads as "not selected" rather than "disappeared" |
| Wind-down moment | from 101f (≈1.5s after selection), 18f smooth in-out | 1.5s is the shortest dwell for the viewer to see the selected state; cut to 0.5s and it is rushed |
| Move up and narrow | to y=330, scale to 0.88, horizontal correction back to the centerline | Without the centerline correction it sits off to the left after moving up and reads as "dragged away"; scaling below 0.85 drops text below 32px |
| Checkout order | original price, then strike, then current price, then savings pill, 8-10f apart | Show the old price first, then strike it, so the viewer can read the cause and effect of "it got cheaper" |

## Known pitfalls
- The selected chip's recentering offset is computed from fixed chip widths (offsetWidth is not measured at
  runtime). When changing copy, update the width table too, or the text overflows or the chip drifts off the
  centerline after moving up.
- The other chips' `transform` must be explicitly `'none'`; do not rely on flex auto-reflow, or the rest will slide
  horizontally when they go to zero.
- Placeholder content: 5 billing-period option names (Annual billing … Nonprofit rate) + checkout
  「$42.00 → $34.44/mo、Save 18%」; replace all of it in production. Option names that are too long will burst the
  fixed widths (the third, "Two-year commitment", is the long-name stress test).

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/chip-grid-single-select-blackout/
(ChipGridSingleSelectBlackout.tsx)
