---
id: ui-entrance/neon-frame-forerun
name: "Neon Frame Forerun"
summary: "A strongly foreshortened right-angle neon frame draws itself from both ends starting at the left edge; the page inside goes from dark to lit while components and text drop in from 3D space above with matching soft shadows, staggered, finishing as the page lights up; the background neon group (an echo tunnel of the same frame in the demo) goes out at the end."
use: "An \"entrance ceremony\" for a UI panel in a dark-scene brand film (frame first, content after); the first appearance of a feature area; opening a neon or cyberpunk-toned section."
duration: "frame draw ~0.7s + light-up and drop-in ~2.7s + background shut-off ~1s; whole segment 4-4.7s (demo 140f)"
energy: 4
tags: [neon, frame, 3d, drop-in, dark-scene, effects]
---

> Energy: three layers of motion stack up, but all serve the same single entrance.

## Intent
Frame first, then fill. The neon outline races around from both ends like runway lights to mark the position, announcing "something is about to appear here." While the page inside the frame goes from dark to lit, components drop down from the air with shadows, so the viewer sees the interface being "placed" into the frame. The three layers of motion (frame draw / page light-up / component drop-in) must **interlock in sync**: drop-in progress advances in step with light-up progress and finishes slightly later, and the frame light finally merges into the panel glow. The background neon tube group goes out at the end, handing the brightness to the lead to close.

## Motion essentials
- Neon frame: a strongly foreshortened right-angle frame. Two white-hot heads start from the midpoint of the left edge and race apart up and down (20f, swift: fast start, braking to collide at the midpoint of the right edge with a flash). The tube is four stacked stroke layers of glow (wide soft halo / mid halo / color core / white-hot core), no blur filter, which is cheap and sharp. Once formed, the core line retreats to a hairline and the frame light merges into the panel rim glow.
- Page light-up: only after the frame closes does the page rise out of black (16-30f), then go from dark to lit (24-84f smooth). At the same time a cool purple dark overlay retreats from the left edge to the right, which reads as "the neon lights up the page."
- Component drop-in: **real 3D hover**. Panel and components are both inside preserve-3d, components at translateZ 120-170px, and each casts a same-shape silhouette soft shadow onto the panel (higher means larger, blurrier, fainter, offset toward lower right). Brightness uses brightness on leaf nodes; do not put filter/opacity on a 3D parent (it flattens the 3D). Each piece takes 24f of accelerating fall + soft landing, with landing points from 54 to 104f staggered "sidebar top to bottom, then main area top to bottom" (dense first, sparse later), finishing ~20f after the light-up.
- Background: 5 echo layers of the same frame in depth (translateZ receding, each layer scaled up) form a neon tunnel. After the frame closes, the layers "strike" one by one from near to far (deterministic flicker like a fluorescent tube starting). At the end the middle layers go out first and the two ends go out last (94-118f).
- Camera: rotateY −30° to −12° (0-96f EASE.out long deceleration), then a very slow further 1.5° turn during the hold.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Frame draw | 20f, two heads racing toward each other (swift) | A single head drawing reads as drawing a diagram; >30f and the viewer gets impatient for the content |
| Hover height | translateZ 120-170px, shadow tightens with height | Ruling: too low a height + too early a start = shadow not perceptible (v3 round-1 rework raised it 1.7x and delayed it) |
| Drop-in window | 24f per piece; landings 54 to 104f, finishing ~20f after the light-up | Drop-in finishing before light-up = dropping furniture into a dark room; lagging too much reads as two separate scenes |
| Stagger | Staggered starts, falls overlap in parallel (EASE.out distribution, dense first then sparse) | Serial waiting was cut (general ruling on drop rhythm) |
| Background shut-off | Middle out first, ends out last; each layer flickers out over 6f, 7f between layers | Without shutting off, the lead does not stand out; all going out on the same frame reads as a power cut |
| Drop-in granularity | Card/row level (brand, 4 nav items, greeting, 3 number cards, 4 task rows) | Finer granularity costs more; fewer elements means each is larger and easier to read |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. The parameters are a tuning starting point, not a production final; on first real use, re-verify against real material.
- Hovering drop-in is the core signature of the clickup language (a verified taste signal). This card shares the FloatWrap pattern with graze-face-tour. If the shadow is not perceptible, it is as good as not done.
- Division of labor with brand-frame-snap: that card is a beat scene of a brand frame clicking into position; this card is an entrance ceremony of frame-first plus content drop-in, where the frame is only the prelude.
- Note on a derived direction: a camera-rotation variant (camera arcs left to right while dropping in) was once marked "revise and look again" (with the requirement that all components drop in at the same time). It has been consolidated into the neon-frame-orbit-drop card.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/neon-frame-forerun/
(NeonFrameForerun.tsx)
Source footage: clickup-30.mp4
