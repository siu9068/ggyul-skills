---
id: transition/print-texture-transitions
name: Print texture transitions
summary: "Print-texture transition. ink-bleed-reveal: a whisker-edged ink bleed spreads and eats the old scene."
use: The paper-and-ink aesthetic option for scene-change seams; a third family alongside the three handoff styles and the travel styles, the "medium development" type of transition.
duration: "4-4.5s (bleed section 55-80f + still ending >=30f)"
energy: 3
tags: [transition, ink, paper, texture, reveal]
---

## Intent
The transition vocabulary already has handoffs (the three shot-transitions styles) and travel (transition-travel), both spatial or optical metaphors. This style opens a third family: **the medium metaphor**. The new frame does not "arrive", it is "printed and dyed" into place, drawing directly on the physical imagery of the library's paper-and-ink aesthetic: like a drop of ink landing on rice paper and spreading to eat the old scene, organic and with a handwritten feel. It has a natural affinity with paper/ink-toned videos, and is another "medium family" seam option besides light-leak-burn (accent-color light leak).

## Style selection
| Style | How | Use |
|----|------|------|
| A ink-bleed-reveal | The new page spreads from the ink drop point through an organic circular mask with whisker-like bleed edges, eating the old scene at an uneven pace | Replacing old scene with new; handwritten, narrative tone |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Bleed edge | SVG mask white circle with `feTurbulence(fractalNoise, baseFrequency 0.02, octaves 3, seed fixed)` + `feDisplacementMap scale 60→160 rising per frame` | The filter only roughens the mask shape, content always stays sharp; the seed must be hardcoded (determinism) |
| Spread | Radius [20,98f] to [0,1450px] Easing.out(quad), multiplied by `1+0.08·sin(0.32f)·env` for uneven pace jitter (env decays to zero over the last 20f) | Constant-speed circle expansion reads as an ordinary iris; the jitter is "the ink's temper" |
| Ink edge | Two mask circle layers leading the new scene by 20-42px: outer edge 0.42 opacity + 3.2px feather, inner core 0.86 + 1px feather, plus an outer +110px heavily feathered wet halo (0.12); a small ink dot lands first at 14-22f | Without an ink edge it reads as an ordinary iris wipe; too wide and solid an ink edge reads as a burned hole in paper |
| Development | New scene inside the mask scales 1.035 to 1 (20-100f ease-out), returning exactly to 1 before the mask is removed | If it doesn't settle, it jumps on the mask-removal frame |
| Mask removal at end | After the bleed fills (frame ~100), remove the SVG mask and lay the new scene directly | feTurbulence has subpixel jitter; if not removed the ending is never truly still (ruling from actual renders in this batch) |
| Ending | True stillness >=30f after the new scene is in place | R1 |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- One style per seam, same rule as shot-transitions: medium transitions are not stacked with white flash or screen shake. This style plus light-leak-burn (medium family) total <=2 per video; more and the video reads as a print shop ad.
- In the middle of the bleed, old scene content briefly shows through the noise holes in fragments. Reading as ink-stain texture is an acceptable organic effect, but if the old scene has highly recognizable elements such as faces or logos it reads as a glitch; avoid that.
- Slow transition (55-80f action section). Do not use it in fast back-to-back sections; use shot-transitions style B whip-pan there.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/print-texture-transitions/
(InkBleedReveal.tsx)
