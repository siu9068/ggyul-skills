---
id: camera/space-camera-moves
name: Space camera moves
summary: Two 3D spatial camera moves. exploded-view blows components apart along Z and reassembles them; drone-dive-landing dives down like a drone and lands.
use: Highlight sections that shoot a flat page as a 3D object. Both moves are "big moves", at most 2 in total per film.
duration: "A 170f (5.7s, full run of explode, hover, reassemble, closing title); C 105f (3.5s, dive 69f + landing hold 36f), one-way dive"
energy: 5
tags: [camera, 3d-space, exploded-view, drone-dive, highlight]
---

> Energy: High

## Intent
The depth-layer card adds depth to a pan: the layers move, but the page is still a page. These two moves go further: the whole page is treated as a 3D object, and the camera (or the world) performs live-action-grade maneuvers around it. Each move holds its own narrative meaning: A says "see what it is made of" (teardown display, Apple launch film language); C says "slam from the global overhead view onto the hero" (a god's-eye view diving straight into the hero close-up, wide to focus).

## Choosing between the two

| Move | How | Section |
|----|------|----------|
| A exploded-view | The whole page lies flat in 3/4 axonometric; components explode along the page normal, staggered, and hover (with numbered callouts); one beat later they reassemble in reverse order and land with a hammer-down close | Architecture/composition display: "what's inside this product"; module overview sections |
| C drone-dive-landing | Hover at a near-vertical overhead angle, then a hard plunging dive, then air-cushion deceleration to stop on a hero card close-up | Opening establishing shot into the topic; chapter starts that slam from a global map into a single point |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A spatial base | perspective 2400 + `translate·scale·rotateX(54°)·rotateZ(−34°)` axonometric + preserve-3d; while exploding the camera pulls back 0.56 to 0.47 and moves down to leave frame room for the layer stack; during the hover it orbits rotateZ +10° and the overhead angle closes by 4° | A slight front-on tilt (18°/−12°) only reads as "lifting"; lying flat in axonometric is what looks like an exploded view; orbiting during the hover lets inter-layer parallax read as depth |
| A explode | 5 layers at translateZ 150/270/400/520/640, spring (damping 15, stiffness 120), staggered 5f | Layers farther back on the page (toward the top) must go higher, otherwise lower layers rise and block the ones above; identical depths read as the whole page lifting |
| A reassemble | Callouts leave first (ease-in 8f), layers return in reverse order ease-in 14f, staggered 3f; on the seating frame the whole group sinks 8px with a damped rebound and the tabletop contact shadow tightens, then a light sweep passes over the whole page | The hammer-down is required: without it the reassembly reads as a limp fade-in. But do not use screen shake (Q3); sink-and-rebound + shadow tightening gives the same "click" |
| A depth anchors | Each layer's shadow on the base plate moves down, softens, and fades with height + a thickness edge behind each layer + the base plate reveals dashed component slots | Missing any one of the three cues blurs the inter-layer relationship |
| A callouts | Anchor = 3D projection of the midpoint of the layer's outer edge (hand-computed with the same matrices as the CSS); two columns left and right, horizontal leader lines with one bend before the column; title 44px + caption 30px, stroke 8f + rise 12f, staggered 6f | Leader lines pulled from the middle of a layer cross other layers; callout text <32px is unreadable |
| C travel | One p drives rotateX 72° to 0 + scale 0.42 to 1.35 + translate converging; origin pinned to the hero card center (e.g. 518,335); the page is laid out at the end scale 1.35 + CSS zoom rasterization then scaled back, so close-up text stays sharp | One p = one camera, one maneuver; separate drivers read as three animations fighting |
| C speed curve | 0-24f god's-eye establish + upward anticipation (travel backs off 2.5%), then main dive 25f Easing.in(cubic) covering 82% of travel, then air cushion 20f Easing.out(poly(5)) covering 18%, then landing hold 36f | The sharp speed drop at the switch frame = the feel of the air cushion catching it; the 82/18 ratio matters more than the frame counts |
| C atmosphere | Scene wrapped in CameraMotionBlur(shutterAngle 220, samples 12), background and grain kept outside the blur; the page hovers above a dot-grid ground in the same 3D world (starting lift 150), and the dot grid rushes toward the lens during the dive; a same-shape ground contact shadow tightens and solidifies with the descent and fades to 0 just before touchdown; after landing a light vignette darkens around the hero to pull focus | The soft shadow sells "hover height", blur sells speed; missing either dimension looks fake. Large gradients inside multisampling quantize into color rings, so keep the background outside the blur |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not production-final; the first real use must re-verify with real assets.
- Both moves need layered real screenshots / high-res textures. A needs the page screenshotted in component slices (top bar / sidebar / cards each as a separate image; a single full-page image cannot explode). C ends on a close-up, so first process the asset with the high-resolution rasterization technique from aesthetic rule Q2.
- Common mistake in C: Remotion has no Easing.quint, write Easing.poly(5) (a pitfall hit in this batch's actual renders).
- The A component layout must reproduce the original page grid with absolute positioning (5 layers in the demo: sidebar / chart / assistant / metrics / command bar); flow layout cannot do per-component translateZ.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/space-camera-moves/
(DroneDiveLanding.tsx / ExplodedView.tsx)
