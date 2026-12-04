---
id: camera/steep-tilt-glide
name: Steep tilt glide
summary: With a locked camera, an upright page stands sideways at a strong 60° perspective (right side near, left side far) and slides past the lens along its own 3D horizontal plane (the subject moves, the camera does not), with speed ghosting, text and components dropping from the air, and a dark-to-bright reveal.
use: Showpiece tours of long pages or multi-block UIs (content slides past a fixed camera in sequence); dark-field neon tone; a "side skim" camera position that complements the surface-grazing camera card.
duration: "4s (120f) single shot; the wider the page, the longer it can run"
energy: 4
tags: [camera, ui-entrance, steep-perspective, glide, floating-drop]
---

> Energy: Medium-high (perspective showpiece plus continuous motion, but the rhythm is even)

## Intent
Stand the page up as an angled wall: the camera is nailed in place, a strong 60° perspective puts the right edge in your face and lets the left edge vanish at the vanishing point, and the page itself slides sideways along its own plane. Content passes by in sequence like train cars. The essential rule is **the subject moves, the camera does not**: perspective/origin/rotY are constant throughout, and the only moving value is the page's local translateX. Once the camera moves, the meaning becomes a camera showpiece; here the drama is "the page presenting itself". The angle converged to exactly 60° over three rounds (-45° "wrong", -53° "a bit more", -60° chosen).

## Motion essentials
- Camera constants: perspective 1100, origin 30% 58%, rotateY(-60°) + rotateZ(-2°), transformOrigin left top; not a single number changes for the whole shot.
- Page: an ultra-wide panel (6200×2400 in content coordinates) sliding along local X from +60 to -4100, bezier(0.3,0.12,0.72,0.9). Soft start then near-constant speed; the tail slope does not reach zero (no settling to a dead stop).
- Speed ghosting: trail layers = reprojection of local positions at past times (three layers at f-1.6/-3.2/-4.8, decreasing weights), with opacity ∝ slide speed (thicker ghosts when fast).
- Airborne drop: page elements in FloatWrap float 230-280px with same-shape soft shadows and land staggered as the slide progresses (tour grammar).
- Brightening: the panel starts darkened to 0.7 and reaches full brightness over ~1.4s; an extra gradient shadow on the left edge recedes along with it.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Tilt angle | rotateY **-60°** (exact value set by the user) | -45° cut as "wrong angle", -53° "a bit more"; beyond -70° content is unreadable |
| Motion model | Camera fully constant, page moves itself | **Essential**: the camera-pan version was cut with "the camera is fixed, the page itself moves along the horizontal plane of its 3D space" |
| Slide curve | bezier with nonzero tail slope | A mid-way dead stop was caught (v4 rework); fully linear loses the breath at the start |
| Ghosting | Opacity ∝ speed, three layers f-1.6/-3.2/-4.8 | Constant ghosting reads as a double-image glitch |
| Page width | >=3 screens of content | Too narrow and the slide is done in two seconds, it cannot carry a shot |
| Airborne drop | Staggered (tour grammar) + shadow follows height | For the semantics ruling see the graze-face-tour / orbit-drop three-card family |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not production-final; the first real use must re-verify with real assets.
- Angle ruling: the perspective angle is this card's identity. Suggested fine-tuning range in production is 55-65°; going outside it means switching techniques.
- Division of labor with graze-face-tour: there the camera moves (grazing tour) and the page is still; here the camera is still and the page moves. Pick one per section.
- Hand-drawing an ultra-wide page is costly; in production a real long screenshot can replace it (the slide logic stays the same).

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/steep-tilt-glide/
(SteepTiltGlide.tsx)
Source film: clickup-30.mp4
