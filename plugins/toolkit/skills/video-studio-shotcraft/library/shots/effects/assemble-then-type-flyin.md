---
id: effects/assemble-then-type-flyin
name: Assemble then type fly-in
summary: On an empty dark grid, text-free component skeletons fly in from all sides and snap into place; then the text flies in character by character, rotating through 3D space, headline first and small labels last, until the page is complete.
use: Openings where a page or poster "grows itself"; showing what a layout product can do; a two-stage story from skeleton to finished piece.
duration: "about 5.6s (168f@30fps)"
energy: 4
tags: [effects, assemble, fly-in, 3d-text, per-character, page-build]
---
> Energy: medium-high (the skeleton stage is sparse, the text stage is dense, energy rises steadily to the end)

## Intent
Split "page generation" into two stages with clear meaning: first build the skeleton (frames, cards, dividers, color blocks, no text at all), then fill in the text. The text lands with per-character 3D rotation because the skeleton stage uses only flat translation. The two stages must move in different dimensions, otherwise the viewer cannot read "this is step two".

## Motion essentials
- Once built, the demo is the video-shotcraft dark launch page (graphite look, film gold accent2 is the only accent color; the nav bar is the lens-mark logo plus the video-shotcraft wordmark, and the headline is the brand line "Frame motion. / Craft the shot."), in native 1920×1080 coordinates. Frame 1 already shows 12-column layout guides, which fade out once the skeleton is complete.
- 10 skeleton pieces (nav bar, grading-console card plus film-frame color block, lens-mark logo, three color-wheel rings, divider, CTA, secondary button, three metric blocks) fly in at takeoff frames 6/10/15/19/23/27/31/35/39/44. Each piece takes 16f with `EASE.overshoot` to overshoot and settle, with a `from` offset of 120-420px plus ±7° rotation (rotation converges 4f later).
- While the skeleton moves, apply directional motion blur from the true speed (px/frame) (`SpeedBlur` ×0.32, capped at 18px). It is 0 when still.
- 19 text blocks start in order from frame 58 to 114: the 112px serif headline first (58/66), then nav, eyebrow, description sentence, button labels (76-95), metric numbers (96-102), and last the mono small labels everywhere (104-114).
- Per-character 3D: each character holds deterministic seeded random values of
  `dx ±260px / dy ±200px / dz −200→−760 / rotateX ±170° / rotateY ±190° /
  rotateZ ±120°`, applied through `perspective(900px) translate3d + rotateX/Y/Z`.
  Each character lands in 16f with `EASE.snappy`. In flight it gets depth-of-field blur by its distance from focus, and when `a>=1` the transform is set directly to `none`.
- Character spacing within a block adapts: `step = clamp((128 − start − 16)/charCount, 0.35, 1.6)` frames. This guarantees every block finishes landing before f128 regardless of length, leaving a 40f tail where the whole page holds still and breathes (1.5% very slow push-in).
- The "final pass" after everything lands: the CTA powers up from outline to a solid gold fill (118-132), a gold vertical line wipes the film frame from a flat log gray to a warm graded image (124-146), and the control points of the three color wheels move together from neutral to offset positions.
- All randomness comes from `rand(i) = frac(sin(i*127.1 + 311.7) * 43758.5453)`, so it is deterministic and seekable.

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Skeleton timing | 10 pieces, takeoff frames 6 to 44 (4-5f apart) | The skeleton stage takes the first 30%; squeeze it into 20f and it blurs into the text stage |
| Skeleton fly-in | overshoot, 16f, offset 120-420px + ±7° | Same technique as `scanline-assemble-flyin`; without the scanline, the order is read from timing alone |
| Skeleton trails | Directional motion blur, speed ×0.32, capped at 18px | Appears only in fast segments; constant blur reads as out of focus |
| Stage break | Skeleton complete (f50) to text start (f58), 8f gap; guides fade at the same time | Without this half beat the viewer cannot read "this is step two" |
| Text start | Headline 58/66, small labels 104 to 114 | Big text first is a readability requirement: if small text lands first, viewers read the small text |
| Per-character offset | dx ±260 / dy ±200 / dz −200 to −760 | dz does most of the "coming from far away" work; with only dx/dy it becomes a flat scatter-in |
| Per-character rotation | rotateX/Y/Z each ±120°-190° | Large angles give the "tumbling flight" feel; ±30° only looks like jitter |
| perspective | 900px (written into each character's own transform) | 600px over-distorts 112px text; above 1400px the 3D feel mostly disappears |
| Character spacing | clamp((128−start−16)/n, 0.35, 1.6) frames | The 1.6f cap is the slowest speed at which it still reads as "character by character" |
| Clear on landing | a>=1 to transform:'none' | Without clearing, 19 blocks keep compositing layers and long videos drop frames |

## Known pitfalls
- Character spans stay in normal layout flow (`display:inline-block`) and the animation only touches transform. Do not position each character absolutely; any copy change will break the layout.
- Space characters must be explicitly replaced with non-breaking spaces (the code uses `ch === ' ' ? ' ' : ch`). Otherwise the empty inline-block span collapses to zero width and word spacing disappears.
- `start` is 19 hand-written values. When the copy changes, especially with big changes in character count, check that the last block still finishes before f128. `step` only guarantees timing within a block, not between blocks.
- The content is a video-shotcraft sample launch page (title / metrics / color-wheel labels); replace it with the project's own in production. GOLD (graphite's accent2 `#e4c58a`) is the accent color slot. The CTA text color, which turns from gold to dark as it powers up, must be swapped along with it.
- The difference from `scanline-assemble-flyin` is that there is **no scanline**: that card uses the scanline to explain the order, this one uses the two-stage "skeleton first, then text" structure. Do not mix the two.

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/assemble-then-type-flyin/
(AssembleThenTypeFlyin.tsx)
