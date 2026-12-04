---
id: transition/mosaic-reframe
name: Mosaic reframe
summary: 12 tiles morph continuously between three layouts (regular grid, feature mosaic, diagonal cascade), each interpolating its own position and size with a slight per-tile stagger, with holds between segments.
use: Display transitions that show the same content several ways, for example layout capability demos for portfolio, template library or photo album products.
duration: "about 7.1s (214f@30fps; appear 0-22f, hold A, A to B 56-92f, hold B, B to C 132-176f, hold C until 214f)"
energy: 3
tags: [transition, layout, grid, mosaic, gallery]
---

## Intent
Let viewers see "the layout itself thinking": the same 12 pieces of content go from a tidy archive state (grid) to a curated state with hierarchy (feature mosaic), then to a dynamic state with attitude (diagonal cascade).

## Motion essentials
- The three layouts are hardcoded as coordinate tables in native 1920x1080 pixels (content area x 96-1824, y 212-984). A = 4x3 regular grid (gap 24). B = 6x4 cell mosaic (first tile takes a 3x2 large slot, gap 16). C = portrait photo prints 300x372 spread diagonally from (850,214) to (1724,930), with incremental rotation `rot = −15° + i·3°`.
- Each tile **interpolates** center x/y, w/h and rot **independently**, not via a whole-element transform scale, so width and height truly change and rounded corners and shadows do not distort. Position arrives first: w/h converge 2f later, rotation 4f later. The B to C rotation has one light overshoot (bezier 0.45,0,0.3,1.22).
- Repositioning curve bezier(0.75,0,0.15,1) (slow start, fast travel, long soft landing). A to B 26f per tile, B to C 30f per tile. On the way, tiles lift by a sine envelope of segment progress (3.5% scale-up + larger, softer shadow), and settle back down on landing.
- Cause-driven: the accent-color pill in the Grid / Mosaic / Cascade segmented control at top right slides to the next option first (snappy 12f, stretching horizontally on the way), and tiles start rearranging 4f later (parent moves first, children follow).
- Stagger: A to B sweeps by index, dense first then sparse (10f span). B to C spreads out at even intervals like dealing cards (14f span). From B to C the stacking order switches to "later-dealt on top" (state B has no overlap, so the switch is invisible).
- Three states, three tones. State B: the lead image carries a large serif caption (Featured shot / Golden Hour / Shot 01 · Crash zoom · 4.5 s rising word by word). State C: tiles grow a 14px white print border, a large serif title + subline rise in the empty space at lower left, and the last frame is a complete poster (the demo is a video-shotcraft 12-shot storyboard: header logo + wordmark + Storyboard, closing with "Every shot, in sequence." + brand tagline).
- Opening: 12 photos rise staggered along the diagonal (16f snappy). The camera pushes in very slowly from 1 to 1.025 throughout.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Segment duration / hold | A to B 26f, B to C 30f; hold A 30f, B 36f, C 34f | Holds are the breathing room for reading the layout; under 20f the three segments blur into one |
| Control to tile lag | 4f | 0 = causality cannot be read; >8f looks like the control is broken |
| Stagger span | A to B 10f, B to C 14f | 0 = the whole layout flashes mechanically; >24f the wave upstages the layout itself |
| Cascade parameters | Print 300x372, center spacing about (79,65)px, rot −15° + 3° per tile | Incremental rotation is the soul of the "string"; equal angles degrade into a slanted grid |
| Mosaic large slot | First tile 3x2 cells | Swap the slots table to rearrange hierarchy; keep at least one >=2x2 anchor slot |
| Lift envelope | scale +3.5%, shadow elevation 6 to 40 | Too much and it looks like popups flying around; 0 reads as flat sliders |
| Tile content | SVG procedural photos (viewBox + slice ≈ cover, eight warm film-style variants) | When switching to real photos keep the overflow:hidden rounded container + object-fit: cover |

## Known pitfalls
- Independent center/size interpolation means you **cannot** switch to `transform: scale`. Size animation causes children to reflow, so images need `object-fit: cover`.
- The last tile in segment C deliberately extends past the bottom of the frame; the frame crop is part of the composition. C's diagonal must avoid the wordmark at top left and the control at top right, and leave the lower left for the title.
- Portrait prints crop landscape photos to a middle strip: keep the photo subject near the horizontal center. The lead image's sun sits right of center to make room for the lower-left caption.
- Stacking order can only switch in a state with "no overlap" (the B to C start frame). Changing zIndex mid-overlap shows tiles jumping layers.
- With segment windows + stagger + lag combined, the last tile settles B to C only at about 176f. If you add segments, compress the earlier segments instead of pushing things later (so everything settles before t=1).

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/mosaic-reframe/
(MosaicReframe.tsx)
