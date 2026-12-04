---
id: effects/aurora-bloom-bg-flip
name: Aurora bloom background flip
summary: Soft-focus purple and orange blobs rise from the bottom of a light gray background, then the whole background drops to near black in about 0.36s and the blobs dim to an afterglow; the copy blurs out and the next line blurs in, with a gap between them and no cross-fade.
use: Narrative turning points ("For many years..." to "everything changed"); the beat in a brand film that moves from setup to accent; section changes between light and dark palettes.
duration: "about 5.2s (156f@30fps)"
energy: 5
tags: [effects, transition, background-flip, aurora, blur-text, light-to-dark]
---
> Energy: low to high (the first 2/3 is build-up; the moment of darkening is the accent of the whole piece)

## Intent
Use the background inversion as an accent mark. For the first 56% the aurora rises slowly and the viewer settles into the light background. Then, in under 0.4s, the whole frame drops to near black. This reads more like "turning the page" than any zoom or white flash. The line change in the copy must land after the inversion, with a gap in between, so the viewer takes in the image change before reading the new line.

## Motion essentials
- Three `blur(60px)` blob layers rise from the bottom of the frame: main purple `rgba(107,79,224,.85)` at 90%×85%, orange core `rgba(217,122,74,.9)`, and a white blending edge `rgba(255,255,255,.8)`.
- Rise `seg(0.04→0.56, outCubic)`: `translateY 32%→−6%` + `scale 1→1.25`.
- Inversion `flip = seg(0.57→0.64, inOutQuad)` (normalized 0.07 ≈ 0.36s):
  background `mix([236,236,236] → [10,10,18])`, blob opacity 1 to 0.4 to dim it to an afterglow, and the white blending-edge layer is removed directly with `1−flip`.
- The orange core drifts slowly sideways on its own with `translateX ±8%` (2.2 cycles over the whole piece), so the blob has internal relative motion instead of rising and falling as one block.
- Line A goes out word by word with `blur 0→8px` plus fade (starting at t 0.40, stagger 0.04, 0.10 each, inQuad). Line B comes in word by word with an `outQuint` blur-in (starting at t 0.70, stagger 0.05, 0.11 each). After landing, its color shifts from DEEPP purple to white within 0.09. It is final at t≈0.90 and then holds still for ≈0.5s.

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Blob blur/size | blur(60px), main layer 90%×85%, container inset −10% | Below 40px blur you can see the circles, and it becomes "color balls" instead of "light" |
| Rise | translateY 32% to −6% + scale 1 to 1.25, t 0.04 to 0.56 outCubic | Taking over half the duration is deliberate: the longer the build-up, the heavier the inversion |
| Inversion duration | t 0.57 to 0.64 inOutQuad ≈ 0.36s | **The make-or-break value**: stretch it to 1s and it is a gradual transition, not an accent |
| Background | #ececec to #0a0a12 (not pure black) | Pure black causes banding at the edges of the afterglow blobs |
| Blob dimming | opacity 1 to 0.4, white blending-edge layer goes to zero at the same time | Without dimming, the purple and orange overexpose in the dark and smear into one mass |
| Orange core drift | translateX ±8%, 2.2 cycles over the whole piece | At 15% amplitude you can tell it is "a ball moving" |
| Line A blur-out | Per word, stagger 0.04, 0.10 each, inQuad, blur to 8px | inQuad makes the exit accelerate, so it reads as "swallowed by the light" |
| Line B blur-in | Per word, stagger 0.05, 0.11 each, outQuint, + purple to white within 0.09 | The color shift lands a little after the entrance and turns white only at the settling moment, which signals "final" |
| Gap between lines | A done at t≈0.58 to B start 0.70 (≈0.6s with no text) | A cross-fade smears the two lines together; the gap is what reads as "page turned" |

## Known pitfalls
- The white blending-edge layer (blobC) only works on a light background. It must be removed with `1−flip` during the inversion, otherwise a gray haze stays in the dark scene.
- DEEPP/PURPLE are the **intrinsic light colors** of this effect, not a brand color slot. To switch to project colors, swap all three blob layers plus the line B text color as one set. Swapping only the text color disconnects it from the background.
- The demo copy is the video-shotcraft narrative turn ("Promos took weeks" / "Meet video-shotcraft"), with word count and word length close to the original's "For many years" / "everything changed". The per-word stagger rhythm depends on word count and length, so new lines need the 0.04/0.06 intervals retuned.
- The background is written per frame by JS to `background` (a solid color from `mix()`). Do not use a CSS transition, or the color will be undefined when seeking to an arbitrary frame.

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/aurora-bloom-bg-flip/
(AuroraBloomBgFlip.tsx)
