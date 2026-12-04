---
id: ui-entrance/page-waterfall-wall
name: "Page Waterfall Wall"
summary: "Real page screenshots cut into 3-4 columns scroll endlessly at different speeds and in opposite directions on a 3D wall tilted back; parallax plus a slow camera push gives an overview of \"more content than you can watch.\""
use: "Sections about volume of \"many pages / many features / many templates\"; the middle stretch of a montage or a product-breadth shot after the intro."
duration: "4-6s (an endless loop body; trim the length to what the section needs)"
energy: 3
tags: [wall, scroll, parallax, montage, screenshots]
---

> Energy: flowing display type.

## Intent
A flowing overview: let the viewer "see many pages flow past" in a few seconds, read as volume, not detail.
Division of labor with outro-group-photo-launch: that is a **gathering** overview (elements fly in around the wordmark and freeze in a group photo, meaning "these belong to the same product"); this card is a **flowing** overview (content keeps flowing past without freezing, meaning "there is still a lot we have not shown you").
Division of labor with wall-reveal-moves: that is the wall's **entrance move**; this card is the wall's **ongoing state**. You can enter with that card and hand off to this one to keep flowing.

## Motion essentials
- Lib component `assets/lib/VerticalTicker.tsx`: the parent layer uses perspective(1000px) rotateX(20°) scale(1.2) to tilt back into a wall; each column is doubled as [...items,...items] and progress modulo drives translateY 0 to -50% for a seamless loop; gradient masks at top and bottom soften the edges.
- Different speeds in opposite directions are what make the parallax work: the 3 columns have staggered loop durations (e.g. 12/9/14s) and the middle column runs in reverse. Same speed, same direction reads as one large image scrolling; only different speeds in opposite directions read as "independent columns."
- The slow camera push lives on the outer layer (scale 1 to 1.06 linear across the whole shot). The wall loops by itself and the camera moves one way; the two motion sources go in different directions and do not fight.
- Material: real page screenshot slices (after Q1 desensitization). Card-level slices work better than full-page long images: full-page slices scroll by before the viewer can read them, while card blocks have complete, recognizable outlines.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Column count | 3 (1080p) / 4 (ultrawide) | 2 columns do not read as a "wall"; at 5 each column is too narrow and the texture blurs |
| Loop duration | Adjacent columns differ by ≥25% (12/9/14s) | Too little speed difference and the parallax does not read; the fastest column under 7s starts to read as "spam scrolling" |
| Direction | Middle column reversed (-1,1,-1 or alternating) | All the same direction = one large image; a reversed column is the strongest evidence of "independent columns" |
| Tilt / perspective | rotateX 20° / perspective 1000px | >25° and the top rows' text gets squashed by perspective (Q2); <12° and the wall does not read as tilted back |
| scale | 1.2 base + slow push to ~1.26 | 1.2 is the floor that compensates for perspective shrinkage; below it the corners show the background. The demo puts the enlargement and the slow push on an outer CSS zoom (layout-level scaling), so the slice text is not enlarged and softened (Q2) |
| Mask height | 200px | Too short and rows enter and leave hard; too tall and fewer than 2 rows remain visible |
| Loop period | The -50% translation must exactly equal one copy's period (content height + n·gap) | The lib already guarantees this with marginBottom; a hand-written implementation using flex gap will be off by gap/2 and jump a frame |

## Known pitfalls
- **The parameters are borrowed from an external implementation (remotion-3d-ticker) and are not a production final; on first real use, re-verify against real material.**
- The total height of each column's items must be ≥ the effective viewport height (otherwise the same slice shows twice on screen, which breaks the illusion). Do not reuse the same image across columns; the same image appearing in two columns at once reads as a lack of material.
- This card is an atmosphere/spread shot, not an information shot: the text on the slices only needs to "look like a real page," not be readable in full. If you want the viewer to read a specific block, hand off to spotlight-hero-card for single-lead treatment.
- P4 deduplication: coexisting with the outro group photo in one film is fine (one flows, one gathers), but the waterfall wall appears only once per film; a second appearance reads as padding.

## Reference implementation
upstream: repos/video-shotcraft/assets/lib/VerticalTicker.tsx (core component);
demo at upstream: repos/video-shotcraft/demos/ui-entrance/page-waterfall-wall/ (PageWaterfallWall.tsx / VerticalTicker.tsx).
