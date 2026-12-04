---
id: transition/card-flock-tumble
name: Card flock tumble
summary: Three UI page cards tumble in 3D from their thin edges into a stepped formation (sharp throughout, one continuous smooth spline), keep turning slowly after landing, then quickly collapse into the center and burst into a single turbulent smoke ring that spreads, with giant type across the frame to close.
use: Energy climax sections (a burst transition from a group of feature pages to the brand slogan); neon or aurora dark-scene tone; sections where "multi-page capability" collapses into one sentence.
duration: "tumble ~1.5s + slow-turn display ~0.3s + collapse 0.3s + smoke ring and giant type ~2s; 4.5s total"
energy: 5
tags: [transition, 3d, cards, climax, smoke-ring, typography]
---

## Intent
Three page cards tumble through 3D space and line up like flung playing cards, show themselves, then get sucked into the center in an instant and burst into a ring of smoke, with the brand's giant type breaking out through the ring. "Capability showcase, energy collapse, slogan burst" in one breath. There are three vital points. **Smoothness**: edge-on to tumble to landing runs on one Catmull-Rom spline with a continuous derivative; the jolts of piecewise interpolation get noticed. **No stopping**: after landing the cards keep a low angular velocity slow turn until the collapse (a still section was rejected with "don't stop, keep it rotating"; a climax has no still frames). **Sharp throughout**: all motion blur and depth-of-field blur removed (rejected with "don't add blur effects").

## Motion essentials
- Tumble: each of the three cards follows a Catmull-Rom spline k0 (near 90 degrees thin edge) to k1 (mid tumble) to k2 (stepped landing), driven by Easing.out(cubic), ~44f.
- Slow turn after landing: idle drift ry +0.34 deg/f, rx -0.1 deg/f, rz +0.05 deg/f (14f quadratic ease-in to avoid a jolt joining the spline), not stopping before the collapse.
- Collapse: 10f Easing.in(quad), accelerating straight from the slow-turn pose into the center while shrinking. Opacity stays full for the first 60% (the "sucking in" motion must be clearly readable).
- Flash core: on the same frame the collapse arrives (70f), a white-hot core in the center plus a 12% full-screen micro-exposure, 6f exponential decay, and the ring grows out of the flash core. This fills the energy gap between the collapse and the giant type. Radial light only; no geometric stroked ring and no particles (both were rejected in rulings).
- Smoke ring: **a single one** (multiple rings were rejected). feTurbulence with three displacement sets (fluffy edge / bright patches / dark patches) plus a cream-peach to pink to purple gradient on top (aurora band), blended with screen. Broken fluffy edge, light and dark patches, decelerating outward growth, very slow decay that lingers, no water-surface light in the center; zero leftover particles.
- Giant type: "slams" in 4f after the collapse (74f). 14f snappy shrink from 1.22 to 1, letter spacing tightening from +0.06em to -0.025em, then very slowly keeps growing. Solid white-hot core to pale purple vertical gradient fill plus pink-purple two-layer glow (brighter at the landing moment then settling). 282px italic spanning about 80% of frame width. Above the ring center an eyebrow (demo: video-shotcraft logo stroked plus lowercase wordmark), below a 44px tagline (brand short line), rising staggered. The last frame is a launch poster.
- Background: two rows of 300px single-color pale purple outlined type walls drifting slowly in opposite directions, plus an aurora key light behind the cards holding up the card group. During the collapse the type walls contract toward the center with the suck-in and fade. The card group, collapse point, ring center and giant type share one center (frame center moved down 30px).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Card spacing / size | Heavily overlapped into one stepped stack, scale 1.6-1.74 | Two rounds of escalation rulings: "closer, bigger". The steps must read as one group, not three cards |
| Slow turn after landing | ry ~0.34 deg/f continuous | **Never still** (ruling); >1 deg/f reads as not yet landed |
| Collapse duration | 10f ease-in | The 22f version was rejected with "needs to be fast"; opacity fading early makes the suck-in unreadable (rework ruling) |
| Smoke ring | Single ring, turbulent fluffy edge, very slow decay | Multiple rings rejected; smooth neon ring / particle versions rejected. Match turbulence texture against dense frames of the original |
| Blur | Zero blur throughout | Blur on tumble / collapse was rejected both times |
| Spline | One Catmull-Rom throughout | Piecewise lerp has speed steps; "silky smooth" is the ruling's exact words |
| Giant type entry | 4f after collapse arrives, 14f snappy 1.22 to 1 + letter spacing tightening | The original waited 14f before the type appeared, leaving a black stretch with only a small ring and the climax lost its breath; a slow scale-up (0.7 to 1 / 34f) reads as a fade-in, not a slam |
| Flash core | Radial white-hot core + 12% full-screen micro-exposure, 6f decay | Without it the ring appears from nowhere; adding a stroked bright ring instantly looks cheap (same ruling as the smoke ring) |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- Smoke ring texture ruling: clean graphic rings (stroked circle / concentric waves) were rejected over three rounds. The final version uses feTurbulence turbulent fluffy edges matched frame by frame against dense frames of the original ("make it the same"). The remaining gap is that the noise field is static (it rotates and grows as a whole) with no per-frame turbulent rolling, so the sense of flow is weak up close.
- The smoke ring is the aftermath of the energy collapse, not a celebration hit. Do not add particle confetti.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/card-flock-tumble/
(CardFlockTumble.tsx)
Original source: clickup-30.mp4
