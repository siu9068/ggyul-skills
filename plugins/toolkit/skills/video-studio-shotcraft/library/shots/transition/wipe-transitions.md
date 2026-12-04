---
id: transition/wipe-transitions
name: Wipe transitions
summary: "Geometric wipe transition. blinds-slice venetian blind strips: 12 3D blades flip over in a staggered wave, and after the wave passes the whole page has changed from A to B."
use: A general-purpose transition where neither the old nor new page moves and one geometric boundary sweeps across to hand off; it does not depend on suitable elements in the composition and works anywhere.
duration: "prior state >=20f + wipe ~56f + ending >=40f, about 4.4s (132f)"
energy: 3
tags: [transition, wipe, blinds, 3d, page-turn]
---

## Intent
The transition library already has three families: travel (dive in), hidden cut (cover the cut), and solid block (the page is a physical object). This card is a fourth family, **geometric wipe**: neither the old nor new page moves, one geometric boundary sweeps across to complete the handoff, and the wipe's shape is the meaning. A strip sweep means "venetian blinds flipping blade by blade to change the page". Difference from shot-transitions style C portal (element mask wipe): C uses a real element in the page as the mask (depends on composition), while this card is pure geometry; general applicability is its position. Suits horizontal progression and page-turning semantics.

## How
| Style | How | Use |
|----|------|------|
| A blinds-slice | 12 real 3D blades of 160px (preserve-3d two-sided panels: front is a slice of A, back is a slice of B pre-rotated 180 degrees, backface hidden), sharing a 1900px perspective and rotating rotateY 0 to 180 degrees around their own vertical axes, staggered into a wave; when edge-on they reveal a dark slot behind the blades | Page-turn/progression semantics; pages with a horizontal reading flow |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Wave | Starts at 24f, blade i starts at 24 + 28·(i/11)^0.78 (interval 3.4f to 2.1f, faster as it goes); each blade a physical spring damping 13 / stiffness 75 (~13f to 180 degrees, ≈5 degrees overshoot and settle) | Only 4-5 blades turning at once reads as a "wave"; EASE.out stagger has a 9f first interval, leaving dead time after the first blade, so the wave drags |
| Blade lighting | The face turning away from the key light darkens by 0.5·sin θ (gradient across the blade width), the face turning toward the key light catches a screen highlight around ~35 degrees, and a 2px lit hairline on the blade edge ∝ sin θ; the dark slot revealed when edge-on, #1d1712 to #120d0a, is the boundary line | The real 3D dark slot + lighting is itself the wipe boundary's "bright line"; no need to add an SVG seam line |
| Mask removal | After the last blade's spring converges (|θ−180°|<0.3° for 4 consecutive frames, demo ≈80f), unmount all 3D blades and output page B directly | opacity 0 does not count as removal; leftover clip-path / 3D layers ruin true stillness, and text inside 3D layers is not as sharp as flat |
| Ending | ≈50f to settle after mask removal (>=40f; masthead hairline redrawn once, camera 1.02 back to 1) | R1 |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- The wipe boundary must carry a bright line or highlight. A wipe without a bright line reads as a PowerPoint transition; this is the vital point. This style uses the dark slot revealed by edge-on blades + the lit hairline on blade edges as the boundary.
- Geometric wipes at most 2 per video, and do not use them back to back (two "boundary sweeps" read as template-like).
- Mask removal must wait until the last blade's spring converges (≈80f); unmounting one frame early shows blades jumping position.
- The two pages need strong contrast (demo: warm white paper vs full-bleed vermilion; the two pages are consecutive pages of a video-shotcraft publication with the video-shotcraft wordmark as masthead, giant type "Frame." to "Craft."), and the layout grid should ideally match the blade width (12 columns x 160px). Two pages in the same color family only show the dark slots when they flip.
- Draw vignette / grain only once on the outermost layer, not into each page (each blade slice would carry its own segment of vignette, giving it away at the blade gaps).

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/wipe-transitions/
(BlindsSlice.tsx)
