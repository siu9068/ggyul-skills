---
id: ui-entrance/wall-reveal-moves
name: "Wall Reveal Moves"
summary: "Two whole-wall batch entrances: a bento wall lighting up cell by cell, and a blueprint wireframe drawing into shape; everything appears in place without moving, complementing the fly-in displacement of deck-deal-flyin to form a category matrix."
use: "Whole-wall reveals of feature walls, card walls, or full-page interfaces; sections where the content is already in place and should \"materialize\" rather than \"pour in.\""
duration: "about 5s per variant (A 150f / B 150f @30fps, including the establishing hold and still ending)"
energy: 3
tags: [wall, bento, wireframe, reveal, in-place]
---

## Intent
For "how does a wall of content enter," the library previously had only one answer: deck-deal-flyin, high energy, displacement-based, "things pour in." But not every wall should pour in: a brand section needs gravity, and "from design to real thing" needs to tell the process. What these two variants share is **non-displacement batch entrance**: elements materialize in place, the layout holds from the first frame, and the viewer watches "a wavefront of state change sweeping across a wall" rather than "objects in flight."
To choose, first ask: should this wall "pour in" or "light up"? The former goes to deck-deal-flyin, the latter to this card.

## Choosing a variant
| Variant | Approach | Use |
|----|------|------|
| A bento-light-up, cell-by-cell light-up | A dark 3×2 bento wall (two rows with complementary widths 600/420/420 and 420/420/600, dark card faces) waits dimmed. An accent-color comet streak traces each cell's outline once in turn, and the content then brightens and rises; once all are lit the camera slowly pushes in and settles. Above the wall the eyebrow is the video-shotcraft logo + wordmark, and the main title is "Every shot, tuned in one place." | Weighty content / dark brand sections; a steady-paced feature overview |
| B wireframe-draw-on, blueprint line drawing | The interface is first drawn as a thin-line SVG blueprint in groups, then a glowing accent-color vertical line sweeps left to right, and where it passes the wireframe becomes the real interface (in the demo it is the video-shotcraft workbench, with the mirror-etched logo traced inside the sidebar logo square) | "From design to real thing / from idea to product" stories; a product's first full reveal |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A beat | hold 20f, then cells activate one by one at 12f intervals (all six lit by ~96f), then scale 1 to 1.04 slow push over 25f (bezier 0.33,0,0.2,1), then a still ending | A 12f cascade is the balance between "each cell distinguishable" and "the whole wall drags"; with more cells you can compress to 8-10f, but even spacing is itself the source of this variant's gravity, so do not copy the dealing acceleration |
| A single cell | Dim state opacity 0.18 + translateY 20px; SVG rect pathLength=100 stroke over 8f: a comet segment of 22% of the perimeter (#e8b45e 6px Gaussian glow + #ffe3ae 2.5px bright core) leads, leaving a 1.5px thin edge behind it; when the stroke is past halfway (+6f) the content pops out with back-out(0.3,1.4,0.5,1) over 8f, brightening into place; 12f after the stroke finishes, the streak anneals to a 0.4 steady thin edge | The stroke and the content pop must **relay, not sync**; starting on the same frame reads as the whole cell flashing in. The glow pulse in the middle of lighting uses the parabola lit·(1−lit)·4, with peak amplitude varied slightly per cell seed (sine hash, no true randomness) |
| B line drawing | hold 20f, then groups staggered, each finishing in 30f: sidebar from 20f / top bar from 30f / 6 cards from 40+i*3f / line chart from 52f; SVG pathLength=1 + dashoffset 1 to 0, blueprint cool gray-blue #6c7894 (outer frame 1.6px / inner parts 1.25px) round caps, pale blue 24px dot-grid background + card corner crop marks | The group stagger is where the "hand drawing" feel comes from; all starting on the same frame reads as a printer. Placeholder lines inside cards are staggered again by +3f, with lengths varied slightly by seed hash |
| B materialize | 88-118f the solid layer's clip-path inset(0 right% 0 0) opens left to right over 30f, bezier(0.55,0,0.25,1); the leading edge carries a 4px accent-color vertical line (#ffc46b + double-layer glow boxShadow), fading in at 86-92f and out at 112-120f; behind the line trails a 260px fading band of warm light (the residual warmth of just-developed content) | The line position and the clip edge must be driven by the same scan value; out of sync it breaks the illusion. Leave ~6f of breathing room between the line drawing and the sweep (82 to 88f); sweeping right after the wireframe finishes reads as rushed |
| Still ending | After all motion in either variant has settled, true stillness ≥15f (A counted from the end of the slow push, B from the scan line fading out) | R1 breathing ruling: during the still period all properties are locked, including any leftover glow / shadow / highlight |

## Known pitfalls
- **The demo was tuned on grayscale/placeholder material. The parameters are a tuning starting point, not a production final; on first real use, re-verify against real material.**
- The accent-color strokes / scan line in A and B fall under "single high-quality light effect" (compliant within the three Q4 constraints), but a film lights up a whole wall at most once (P4 technique dedup). Using both A and B in one film counts as two whole-wall light effects; pick one.
- In variant B the wireframe geometry must align pixel for pixel with the solid layer's layout (in the demo it was hand-laid to match FakeDashboard A). Changing material means re-laying the wireframe; if it does not line up, elements jump at the instant the scan line passes, which is obvious at a glance. Changing the brand name / logo also counts as changing material (the text width changes, and the elements after the breadcrumb shift right as a group), so re-match the line lengths to the measured text widths of the solid layer.
- Both variants "materialize in place." Do not mix in displacement entrances (such as adding a translateX fly-in during cell-by-cell light-up). Displacement needs go to deck-deal-flyin; a hybrid ends up as neither.
- Variant A's dim-state opacity 0.18 only works on a dark background (#2a2a28); on a light background the dimming reads as a faded glitch.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/wall-reveal-moves/
(BentoLightUp.tsx / WireframeDrawOn.tsx)

Implementation status: both variants have a reference implementation and an animated Gallery sample.
