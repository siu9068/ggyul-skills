---
id: transition/transition-travel
name: Transition travel
summary: Travel transition, letterform travel. The glyphs of a giant chapter title are a window, and the camera dives into a glyph stroke to change scenes.
use: Seams where the two shots have an "element/container" spatial relationship (technique card, chosen as a complement to the three shot-transitions styles).
duration: "n/a (technique card; demo 150f, main push 52f, holds before and after counted separately, frames taken from adjacent shot budgets)"
energy: 3
tags: [transition, camera, technique, letterform, zoom, typography]
---

## Intent
The three shot-transitions styles are "handoff" types: the previous shot ends, the next shot enters, and the seam relies on a white flash, blur frames or a window to cover the page change moment. This card is a "travel" type: the next scene exists inside the foreground frame as a real element (a glyph hole), and the camera dives in with one continuous spatial move. Viewers follow the same object from start to finish, with no handoff moment. Selection rule: if the next scene can be "present in advance" inside the foreground, travel; if the two scenes only come one after the other with no spatial nesting, hand off. The semantics of letterform travel is "the title is the door" (chapter title card and transition in one).

## Selection table

| Style | How | Seam it fits |
|----|------|----------|
| A letterform-zoom | The giant title glyphs (holes cut with an SVG mask) show the new page through them; an exponential push goes through a hole, takes over the instant the hole fills the frame, and the remaining strokes fly off frame | Chapter title to body; the high-energy replacement for the paper-title-card chapter title card |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A main push through the counter | Cover plate SVG mask (white base + black 900-weight text) cuts the holes; transform-origin aims at the center of a glyph stroke (the hole). Anchoring inside a letter counter makes the push fill the frame with the cover plate, not the hole (demo: the I vertical stroke center in "EDITS" at 560px is 973,515; stroke 107px x 30 > frame width; when choosing the word, let the I stroke fall near the frame's center line so the hole opens from dead center). scale=30^u, u over 52f bezier(0.6,0,0.85,0.5) slow start steep finish; before the push, 26-34f pull back 2% as anticipation | Set ZOOM_MAX by "hole fills the frame": the thinner the stroke, the larger the factor; leave the slow start for viewers to see clearly that "there's something in the hole" |
| A something in the hole | Dark cover plate, bright hole: warm black cover plate vs molten gold gradient video-shotcraft launch page; cards inside the hole are bright too (cream frosted); a blurred orange stroke around the glyph edges drawn only on the cover plate area (light leaking out of the hole) + a 1.5px warm white cut edge | When there are dark blocks in the hole those letters read as "solid letters", and the suspense of going through the hole is gone |
| A only light in the hole, no text | During the title card hold, the page's text/card layers are fully hidden, and the hole only shows a warm gradient + soft light shapes (a cream glow at the card position, a dark red smear at the title position); in the middle of the main push, 64-90f, the content layer fades in from an 18px defocus into focus (EASE.out), and it is sharp by the takeover | When the page title can be read inside the hole, two layers of readable text compete, and the title text reads as "messy" instead of a clean cutout |
| A exit and trails | For scale∈[14,26] the cover plate opacity goes 1 to 0; from u>0.35 the desired blur goes 0 to 20px (divided by scale before writing to blur) + four layers of semi-transparent cover plate ghosts 0.8-3.2 frames earlier, stacked into a radial zoom trail; at the takeover instant the page brightness flashes +12% and falls back | Without dividing blur by scale it gets magnified into a smeared wall; only two ghost layers read as hard-edged translucent color blocks, four layers connect into a trail |
| A background parallax | The page only pushes 1 to 1.08 (0.7·u during the main push, finished with quint-out after takeover, velocity continuous at the handoff) + drifts 28px left over 0-100f; after takeover the shot counter on the render card goes 0 to 12, duration bars fill staggered, and a DONE tag pops | If the background doesn't move the hole shows a dead image; if the background pushes too much it moves at the cover plate's speed and the depth disappears |

## Known pitfalls
- Measure the push anchor on rendered frames (the demo's stroke coordinates were measured from a still frame). Changing font, word or renderer letter spacing all make it drift. After rendering, check the push direction; if the hole is not centered, fine-tune the origin. Do not trust numbers hand-derived from em glyph widths. When the anchor stroke is too far from the frame's center line (e.g. the I in "FILM" at x≈726), the hole opens off to one side and the cover plate on the other side takes forever to clear; change the word so the vertical stroke is centered.
- When the background page pushes to 1.08, 4% gets cropped on all sides: set layout safe margins for "after the push" (demo left/right 200/230, top 122).
- Letterform travel and the three handoff styles do not stack on the same seam, one style per seam. The travel style already carries high energy; wrapping it in a white flash or screen shake reads as a giveaway (same rule as shot-transitions).

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/transition-travel/
(LetterformZoom.tsx)
