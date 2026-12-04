---
id: camera/graze-face-tour
name: Graze face tour
summary: Steep-angle surface-grazing close-up. The lens flies low across the UI surface (sidebar tree, top bar, and lists as terrain); page text starts floating above the interface with matching soft shadows and, as the camera advances, drops back onto the interface one after another with acceleration.
use: Feature area tours (flying over the UI as a landscape); a product "inner world" section with a dark field and neon rim light; interface content entering region by region.
duration: "single segment 4-5s; can be extended by relaying several segments"
energy: 4
tags: [camera, ui-entrance, grazing-angle, floating-drop, soft-shadow]
---

> Energy: Medium-high (continuous camera advance plus continuous element landings, high information density)

## Intent
Shoot the UI as terrain: a steep-angle close-up turns the sidebar tree, navigation, and list rows into passing landforms, and shallow depth of field reinforces the "grazing the surface" feel. The key beat is **text dropping from the air**: text and components do not fade in on the spot. They float above the interface (raised on the 3D z axis), cast a same-shape soft shadow onto the interface while airborne, and drop with acceleration one after another as the camera advances, with the shadow converging and vanishing as height decreases. The viewer sees the interface "complete itself" as the camera passes. The shadow is what makes it perceptible: without the shadow, floating reads as an ordinary position entrance; with the shadow, the spatial relationship is established at once.

## Motion essentials
- Camera: CSS perspective + rotateX/rotateY at a steep angle (the surface is almost skimmed sideways), advancing continuously along a path across the interface. Shallow depth of field = blur increasing with distance.
- Floating elements: initial float height H≈120-180px (raised along the surface normal), easeFall accelerating drop + soft landing (no bounce on landing, or a very slight one).
- Same-shape soft shadow: render a blurred, darkened projection of the element in its original position; blur/offset/opacity all follow the current float height (high = shadow large, blurry, faint; landed = shadow coincides with the body and vanishes).
- Staggered landing: each element's landing time is ordered by the camera's travel direction (passed first, lands first), so the interface "completes in sequence" in front of the lens.
- A long take can be split into relayed segments: cross-fade between adjacent segments (ruling: non-overlapping opacity windows produce black flash frames).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Float height | 120-180px | <80px neither shadow nor displacement reads; >250px landings hit too hard |
| Shadow parameters | blur/offset/opacity converge linearly with height | A shadow that does not change with height = sticker feel; the landed shadow must reach zero |
| Landing stagger | Normalized 0.2 to 0.85 along camera travel direction | All landing on one frame reads as a switch; random order reads as a bug; **stagger = offset start times but overlapping parallel drops**, serial waiting (one finishes before the next starts) was cut |
| Drop curve | easeFall acceleration + soft landing | An ease-out drop reads as a balloon drifting down; gravity comes from acceleration |
| Segment relay | Cross-fade between adjacent segments >=8f | Opacity windows that do not overlap flash black (rework ruling: pure black frame at f100) |
| Depth of field | Blur increasing with distance | Fully sharp reads as flat scrolling; only shallow depth of field gives the "grazing" feel |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not production-final; the first real use must re-verify with real assets.
- Do not let airborne elements be swallowed by the environment's dark band: airborne elements need a follow light / brightening of ~1.3x, otherwise the floating state is imperceptible and might as well not exist.
- Division of labor with space-camera-moves / tension-camera-moves: those two cards are camera language on its own. This card = grazing camera position **+ element drop-landing** as a combined signature; if you are missing either half, use a camera card instead.
- **Landing rhythm semantics ruling** (counter-example to neon-frame-orbit-drop, and vice versa): this card's tour shot = staggered parallel; a whole-group entrance shot must have everything land on the same frame (the staggered version of that card was cut). Picking the wrong grammar gets cut on both sides.
- The original film (clickup-30) is one continuous upward long take; the recreation uses three relayed segments with the segment switches hidden in cross-fades. A true single long take in production costs much more in path planning.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/graze-face-tour/
(GrazeFaceTour.tsx)
Source film: clickup-30.mp4
