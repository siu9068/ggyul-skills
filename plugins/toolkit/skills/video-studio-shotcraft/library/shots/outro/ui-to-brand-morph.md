---
id: outro/ui-to-brand-morph
name: "UI to brand morph"
summary: "Two ways to turn UI into brand. icon-flip-bloom flattens an icon on the Y axis into a vertical line and opens it from that line into the brand mark (the amber bevel slides in after) + wordmark settles letter by letter; input-morph-assemble shrinks an input box into the viewfinder's vertical stroke and drops three shape pieces into construction slots to assemble the full mark."
use: "Brand close or the last beat before the outro; the visual argument that \"the UI you use every day is this brand\"."
duration: "A about 4.3s (130f) / B about 5.6s (168f)"
energy: 4
tags: [outro, logo, morph, ui, wordmark, assemble, spring]
---

## Intent
The brand-close library already has two routes: brand-ink-open draws and presses at the opening, and outro-group-photo-launch gathers elements around for a group photo (gather without changing). This card adds a third: **a product UI element transforms itself into the brand symbol**. Style A is an icon flipping over and becoming the logo (same-position entity swap). Style B is the input box that recurs throughout the film assembling into the brand mark after the final send (multi-element slot assembly). What the viewer sees is "the thing I was just using was this all along", and the causal chain itself is the brand argument.

## Choosing between the two styles
| Style | How | When to use |
|----|------|------|
| A icon-flip-bloom | Icon wobbles twice as anticipation, then Y-axis scaleX flattens it into a vertical line (two trailing ghost layers + blur), entity swap at the thinnest point, the mark opens from the line on an overshoot spring, the amber bevel then slides in along 45 degrees, then the mark shifts left to make room and the wordmark settles letter by letter | Single-icon products; icon and logo shapes differ a lot and need a "flip over and transform" magic-trick feel |
| B input-morph-assemble | Cursor clicks send, text flies away, mark ink spreads from the send button to fill the input box, five values x/y/w/h/r spring into the viewfinder's vertical stroke, then top bar / bottom bar / amber bevel drop in staggered from off-frame into dashed construction slots to assemble the mark, then shift to make room for the wordmark | Films where the input box, a card, or other rectangular UI is the lead throughout; the logo can be decomposed into a few geometric pieces |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A anticipation | 12-34f tilt -12/+14/-18 to 0 degrees, inOut(sin), transformOrigin pinned at bottom 78%; ground soft shadow offsets with tilt and narrows during the flatten | Increasing amplitude reads as "winding up"; a single wobble does not read as a preparatory action |
| A flatten | 34-46f Easing.in(cubic), scaleX 1 to 0.04; two ghost layers opacity 0.22/0.14 + blur 6px, lagging 0.12/0.24 | Accelerating in is what makes it a "flick"; a constant-speed flip reads as a card flip. 0.04 is the thinnest point, and the entity swap happens on this frame |
| A open | from 46f, spring(damping 11, stiffness 130) drives the mark scaleX 0.04 to 1 (with overshoot); from 53f, the bevel slides in along 45 degrees on spring(damping 16, stiffness 170) (cutProgress 0 to 1) | The mark opening from a closed vertical line is what carries "flipped past the thinnest point"; scaling the whole mark directly breaks causality. The bevel arriving 7f late is the second beat; appearing together with the viewfinder, the "carving" does not read |
| A wordmark | mark shifts left -471px at 64-82f to make room (wordmark starts at mark+187, group centered); letters staggered 2.6f, each 12f: scale 1.9 to 1 + blur 14 to 0 (snappy), origin pinned at baseline; wordmark 112px brand font 700, +0.03em (mark height about 2.1x font size) | Compared with the original: each letter lands going from large to small, blurry when large and sharp when settled (scale+blur linked, settling letter by letter), not a horizontal sweep; stagger <2.4f and the "large to small" of each letter does not read |
| B send feedback | cursor moves in over 20f and presses, scale 0.84 + button flashes white 6f; text flies off to the upper right over 11f with ease-in acceleration (+760,-420) + rotate -9 degrees + trail | The fly-off must accelerate; constant-speed flight reads as a pan, not "sent" |
| B ink fill | 28-40f mark ink spreads in a circular clip-path from the send button position to fill the input box (solid color throughout) | Filling with an opacity fade passes through a grayish semi-transparent state; the text must fly off before the fill, or dark text sits on top of the ink |
| B morph | from 30f, spring(damping 15, stiffness 95), 1040x132 r34 to 89x330 square corners (viewfinder vertical stroke, the horizontal bar squeezes straight into a vertical bar), five values in sync, add <=3px trail by spring velocity; the input box shadow is removed during the morph | All five values must be driven by the same spring; interpolating separately makes it fall apart midway |
| B three pieces drop | top bar / bottom bar / amber bevel at 58/72/86f, staggered 14f, each spring(damping 13) dropping from -760px off-frame into its slot; 10f before landing, the slot first draws a dashed construction frame along the outline (expanded 10px), which fades 14f after landing; stretch by velocity / squash on rebound (origin pinned at bottom), drop shadow in the air, flat once landed | The stagger is the rhythm of "assembling"; dropping together reads as rain; without the slot preview, landing points read as random |
| B settle | from 108f, the mark shifts left over 20f to make room and shrinks to 0.7 (clearing space for the 15-character wordmark), construction grid exits, wordmark 110px rises from the baseline letter by letter (1.5f stagger), slogan word by word; from 124f, the whole group pushes in very slowly by 2% | Holding completely still after settling is a dead frame; per-beat scale breathing tends to read as jitter |

## Known pitfalls
- The demo end logo is the video-shotcraft mark (A: soft-light bright field + amber bevel; B: Swiss-grid bright field + cobalt construction lines). Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- In Style A, the entity swap must happen on the thinnest frame, scaleX <=0.05. Swap earlier and the viewer sees the two shapes overlapping and the trick is exposed.
- Style A's wordmark has been changed to letter-by-letter scale+blur settling, stagger 2.2 to 2.6f. For a longer wordmark, watch at normal speed per the perceptibility ruling before setting the interval.
- Style B splits the mark into four pieces: vertical stroke (= input box) + top bar + bottom bar + bevel. In production, decompose your own logo into shape pieces; 3-4 pieces is right, more reads as particles instead of assembly.
- In Style B, anti-aliasing stacks where same-color pieces overlap (the edge row of pixels gets darker), leaving a 1px step at the seams. After assembly (108f), replace the vertical stroke + top and bottom bars with a single viewfinder path of the same geometry.
- Do not layer other animation during the morph: the morph itself is all the information.
- Division of labor with outro-group-photo-launch: that one has all the film's elements fly in around the wordmark for a group photo (gather); this card has UI elements turn into the brand symbol themselves (transform). Pick one for a film's close.
- Sound: A has one "swish" on the flatten and a "tick" on the open/settle; B has one send sound on send, a pop as each piece lands, and silence for the wordmark section.

## Reference implementation
upstream: repos/video-shotcraft/demos/outro/ui-to-brand-morph/
(IconFlipBloomLogo.tsx / InputMorphsIntoLogo.tsx)
Original source: A perplexity-promo 88-91.5s / B slack-promo 40-41s

Implementation status: both styles have a reference implementation and a Gallery motion sample.
