---
id: camera/overhead-camera-moves
name: Overhead camera moves
summary: Two overhead reveal moves. tilt-reveal tilts up from lying flat to straight-on; overhead-tabletop-drop pans across a tabletop card array, then suddenly dives in.
use: Openings or transitions that tell the story with the tilt angle. Use A for a single-page establishing shot; use B to tour several pages and dive into one.
duration: "A 120f (4s) / B 140f (4.7s)"
energy: 4
tags: [camera, opening, transition, overhead, tilt-reveal]
---

> Energy: A medium / B medium-high

## Intent
The library had no overhead viewpoint. crane-rise is a "pan + zoom" rise (the tilt angle does not change), and space-camera C, drone-dive, is a single continuous dive-and-land. These two moves let **the tilt angle itself tell the story**. A is a reveal: the whole page lies flat with rotateX, and the opening shows only a glowing perspective strip along the far top edge (like the first light on a skyline); the camera "looks up" back to straight-on and the content pours into view row by row, like lifting a blueprint off a table. B is a choice: three page cards lie flat as a tabletop card array, the camera pans across overhead and passes them one by one (Wes Anderson tabletop), and on reaching the target page it suddenly dives in and straightens to full screen: "toured them all, picking this one". Selection: use A for a single-page opening, B for multi-page transitions/openings.

## Choosing between the two
| Move | How | Use for |
|----|------|------|
| A tilt-reveal | The whole page hinges on its bottom edge with rotateX 86°, lying flat face up; it tilts up to straight-on over 40f (overshoot −2.2°, then softly back). Angle / scale / hinge position / perspective / eye height all share one progress value | Opening establishing shot; single subject |
| B overhead-tabletop-drop | Card array lies flat at rotateX 62°; the pan segment only moves translateX sideways; in the drop segment the angle / scale / position channels run together to dive in and land as the end card | Pick one after touring several pages; works for both transition and opening |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A overhead angle | rotateX 86° (f0-20 very slow creep to 83°) to −2.2° (f60, velocity reaches zero) to 0° (f70); main segment EASE.swift asymmetric in-out, overshoot return smooth; transformOrigin 50% 100% (bottom-edge hinge) | First version at −55° was too weak: f0 still showed half the page, no "narrow strip" suspense (render ruling). With the eye point below the page plane you see the back side (text in the strip is upside down, render ruling), so the eye point must be above the page. Using out-cubic per segment causes velocity jumps at the seams |
| A linkage | perspective 700 to 1500, eye y from 300px above the hinge to frame center; scale 2.5 to 0.84 (leaves a margin at settle so the stage shows), hinge y 600 to 935; background light pool and dust move down 150px in reverse parallax | Without linked perspective, the initial overhead angle cannot show "just a strip". Without background parallax it reads as the page rotating, not the camera looking up |
| A ending | Camera settles at f70; 38-82 area chart line draws in, at 80f the end dot lights up; 70-120 very slow push-in 1 to 1.018 | Overshoot <=3°; more reads as a spring, not a camera. 69f of pure stillness is too long (> 1s dead frames); the hold needs a very slow push-in |
| B pan segment | 0-50f only changes translateX +760 to −360 (smooth), angle fixed; 50-58 pauses 8f to select (target card lifts 16px off the table, its overhead lamp lights, the other two dim to 35%) | Changing the angle during the pan blurs the two segments' roles (ruling: pan tours, drop commits). Without the selection beat the dive reads as random |
| B drop segment | 58-86f three channels run together: rotateX 62 to −1.6 to 0.5 to 0 (asymmetric curve starting from zero velocity + smooth return overshoot), scale 1 to 2.04 to 2.0 (with a ~5% anticipatory shrink at start), translateX −360 to 0 | The three channels must run together; staggering them reads as two actions. Jumping straight into out-cubic after the pan stops is a velocity jump |
| B card array | Cards 996×560 (exact 16:9), end-card scale 2.0 fills the screen exactly, front-on; transform order translateX, rotateX, scale | With the wrong order the pan produces an arc trajectory |
| B floor | Dark graphite tabletop + hairline grid + one overhead lamp light pool / volumetric beam per card + printed label under each card (01 SHOTS...) | Without a floor reference, the pan segment does not read as "the camera is moving"; the contrast of white cards on a dark table is the layering |
| B ending | Camera lands at f94; 98-118 a gold shot block slides into an empty storyboard slot in the page (one overshoot); 94-140 very slow push-in 1 to 1.012 | 47f of complete stillness after landing feels dead; give one small in-page action as the close |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not production-final; the first real use must re-verify with real assets.
- Under large-angle perspective the cards must have backfaceVisibility hidden + translateZ(4px) as a safeguard, otherwise occasional frames show the back face or depth glitches.
- A and crane-rise-reveal are either/or in one film: both are opening reveals, and two "reveal openings" means no reveal.
- Locking the angle during B's pan segment is essential (separation-of-roles ruling): touring is touring, diving is diving. Mixing them leaves the viewer unsure what the camera wants.
- Both moves are "big camera moves" and are mutually exclusive with space-camera / crane-rise in the same section; a section can have only one camera operator.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/overhead-camera-moves/
(OverheadTabletopDrop.tsx / TiltReveal.tsx)
