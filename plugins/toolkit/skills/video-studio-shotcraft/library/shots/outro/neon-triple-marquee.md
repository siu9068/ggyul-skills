---
id: outro/neon-triple-marquee
name: "Neon triple marquee"
summary: "A three-row counter-scrolling neon marquee recap. Hollow neon-tube giant text of a three-word slogan fills a brick wall shot at an angle, top to bottom; odd and even rows scroll endlessly in opposite directions at constant speed, the rows light up in turn at 1/3 phase offsets, and the rows power off one by one at the end."
use: "End-of-film theme-word repeater section; an \"afterglow\" treatment for a three-word slogan; music sections with no narration."
duration: "4-5s (demo 150f: 18f row-by-row power-on + loop body + 18f row-by-row power-off + 8f lights-out hold)"
energy: 4
tags: [typography, neon, marquee, recap, outro, loop]
---

## Intent
A single marquee row is just web decoration. Stack three rows, reverse odd and even, and let brightness rotate by phase, and it becomes "the theme words parading in formation in front of the viewer". The crux is the **light/dark round**: at any moment only one row is the neon lead, and the others drop to thin outline background. All three rows lit at once is a sign malfunction; lighting in turn is what makes it a recap. Counter-scrolling creates a "surrounded" feel: the top and bottom rows move right, the middle row moves left, the eye is pinned in between, and words keep flowing past from both sides, reading as "there is no end to these three words".

## Motion essentials
- Seamless wrap: copies are absolutely positioned at a fixed, equal unitW spacing, translated by `(frame*speed) % unitW`. Constant linear speed (marquee types are the library's linear exemption).
- Hollow tube letters in three layers using `-webkit-text-stroke` with color transparent: dark glass tube (same color at 0.3 opacity, always on, so the three-row structure is always there), then the powered colored tube body (stroke 6 to 10px + three drop-shadow glow layers at 9/36/90px), then a near-white hot core (2 to 3.8px). Brightness also drives same-color spill light on the brick wall behind (screen blend, so the mortar lines get lit). Adjusting only opacity without glow does not read as "neon powered on".
- Round: period 42f, each row gets a 14f slot, slot length 16f (overlapping the next row by 2f for handoff, so there is never an all-dark empty beat). The first 2 frames of a slot flicker on ignition (0.6 to 0.25 to full), 3f ramp to full, plateau, last 5f ease-in off. This keeps "one lit, two dark" true at all times.
- Camera: the whole wall sits in a 3D plane with perspective 1700, shot at an angle, rotateY -17 to -9 degrees with a very slow smooth pan-in over the whole shot + scale 1 to 1.05. Below the wall is a strip of wet ground; the flipped reflection of the bottom row (3px blur + fade mask) and each row's colored light pool on the ground breathe with brightness.
- Three row colors: ice cyan / magenta / sodium amber (#38d9ff/#ff3d9a/#ffae34), on a blue-black brick wall #0a0b14. The middle row runs reversed and slightly faster (9/11/9 px/f).
- Power on / power off: at the start the three rows run a deterministic ignition flicker sequence in order at 0/5/10f. From 124f, rows power off top to bottom, staggered 6f, each flashing twice before going out, ending on a lights-out poster with only the dark glass tubes left (not fading to dead black).
- Font Avenir Next Condensed Heavy 286px (fallback DIN Condensed / Impact). Word spacing is laid out by canvas-measured width; separators are hollow diamonds ◇ (border same color and weight as the tube in that row).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| font size / row spacing | 286px condensed, 290px row spacing to fill the wall | Gaps between rows >80px read as three banner ads instead of one word wall |
| scroll speed | 9/11/9 px/f, middle row reversed | Condensed letters are denser, so one notch slower than wide type; >20 you see only light bands, not words; three rows same speed and direction reads as the whole layout panning |
| pulse period | 42f, 14f slot per row + 2f handoff overlap | Period <30f the rows fight to flash and it reads as a glitch; >70f the round feel breaks; without overlap there is an all-dark empty beat every 14f |
| brightness range | dark glass 0.3 + powered stroke 6 to 10px + three glow layers | Dark state <0.2 makes dark rows disappear and the "three rows" structure is lost |
| glow | three drop-shadow layers, lit 9/36/90px + wall spill 0.55 | A single layer or <20px reads as plain outlined text, not neon; without wall spill it reads as "text on screen", not "lights on a wall" |
| angled shot | rotateY -17 to -9 degrees, perspective 1700 | >25 degrees the far words squash together and become illegible; 0 degrees goes back to flat and loses depth |
| power on / off | in: rows staggered 5f on ignition; out: from 124f rows staggered 6f power off | Hard cuts in and out read as the footage not filling the frame; the whole group fading out together has no "lights off" ceremony |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- Division of labor with page-waterfall-wall: that card is a vertical waterfall of page screenshots for "content volume"; this card is horizontally counter-scrolling text rows for "theme-word afterglow". The material is words, not pages, and it belongs at the end, not mid-film.
- Division of labor with outro-group-photo-launch: the group photo is the peak final shot (element group photo + launch-event close). This card is the recap setup before the final shot or a low-cost alternative final shot. The two can be chained (this card, fade out, group photo) but not layered.
- Copy count is `ceil(1920/unitW)+3` for headroom. Short words (<=4 characters) have a small unitW; with too few copies a gap shows on the right at the wrap moment.
- Brand-color production version: all three rows can share one brand color and be told apart by brightness, but glow contrast must be at least the demo's range of dark 0.3 to fully powered + three glow layers, or the round will not read.
- Drop-shadow glow inside a 3D angled plane is expensive (the demo renders 150f at 1080p in about 7s). The reflection layer draws only the tube body, not the glow (cheap).

## Reference implementation
upstream: repos/video-shotcraft/demos/outro/neon-triple-marquee/
(NeonTripleMarquee.tsx)
Original source: clickup-30 61-64.5s
