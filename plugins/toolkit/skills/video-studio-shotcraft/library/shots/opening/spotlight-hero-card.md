---
id: opening/spotlight-hero-card
name: Spotlight hero card
summary: In a darkened theater a tungsten spotlight (with a volumetric light shaft) sweeps the page and locks onto one card; after an angled push-in the card lifts and floats, a champagne light beam runs its outline twice, and it settles back into place together with a 3D annotation.
use: A "single hero" product opener; stands up one core object (card, item, module) as the hero of the whole film.
duration: "172f (about 5.7s; lock f34, touchdown f142, 30f true-still hold)"
energy: 3
tags: [effects, camera]
---

## Intent
The opener says one thing only: this card is the atomic unit of the product. The spotlight guides the viewer's eye, the lift and float give the card volume and weight, the outline beam is a metaphor for "scanning / inspecting", and settling back into place says it belongs to this page.

## Motion essentials
- **Lights off**: a real page screenshot (Q1) is multiplied down to ~6-14% brightness across the whole page (warm black rgba(14,12,10), keeping hue); only inside the light pool does the page show its own color.
  Turning on is "throwing the breaker": f1-6 bright, flicker back to 62%, then steady.
- **Light pool**: a multi-stop near-Gaussian falloff (transparent center to fully dark at the edge, not a hard ring) + a low-intensity tungsten warm-white soft-light.
  It wanders through 3 intermediate stops (2-3f pause between stops, smooth in-out), then locks onto the card center: the pool tightens + a 6% pulse at the moment of lock, and outside the pool the page dims one more step.
  After the lock (f38-58, along with the push-in) the screen-space round pool crossfades into **page-space card-shaped light**: under the same camera, a full-page dark layer (translateZ 1px, 0.94 warm black) cuts a soft card-shaped hole at the card's position (tight hole σ22 + a 15% wide spill ring σ60). The card sits higher in z than this dark layer, so it is fully lit edge to edge with native text contrast, and falloff happens only outside the card. The soft-light warm light fades out at the same time (no bloom stacked on the card).
  A warm-white hairline rim light around the card edge + a very faint outer spill keep the outline readable on the dark page. During the hold the dark layer breathes very slowly by ±1.2%.
- **Volumetric light shaft**: the light source is far away above the frame, offset right. A trapezoid shaft hits the pool (outer layer blur 28px, inner layer clip-path, soft edges), with a layer of deterministic floating dust inside. After the push-in the shaft fades by 45%.
- The camera pushes from a full-page straight-on view to an angled close-up (left-side camera position dominant). The focus shifts left so the card sits right of center and the left side is left for the annotation. After the push-in the camera is fully locked.
- The card rises (with overshoot), hovers with a sin bob, then reseats (small press on touchdown + a ring of champagne landing light). The floating shadow falls to the lower left (light comes from upper right).
- An SVG rounded-rect outline beam runs two laps: the first fast and bright, the second slow and weak (champagne gold + white core).
- After the card lifts off, its original slot gets a patch of page background color + a champagne outline, which brightens and disappears at the moment of touchdown.
- 3D floating annotation (hover-3d-annotation technique, C3): to the left of the card, two lines of white heavy sans-serif video-shotcraft tagline "Your product, / in motion." (34px in page space, ≈100px after the push-in). A champagne marker bar grows behind the keyword over 12f (the text flips to ink color), and a dark backing pad under the annotation holds down the neighboring cards' text.
  The annotation layer uses the same camera math as the page (camAt) and is drawn separately above the lighting layer. It is self-lit text and is not dimmed by the lights-off.
  On reseat the annotation drops back to the page plane together (translateZ 92 to 4) and does not leave early, so the ending is a complete poster.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Card choice | cards[3], center x exactly 960 (page center) | Choose the hero card by "composition after the push-in", not at random |
| Camera | Still full page zoom 0.8 (0-40f), then an 18f push to zoom 2.6; rotY 34° dominant + rotX only 8°, persp 1200; focus at card center shifted 105px left, 10px up; locked to the end after the push | A sideways horizontal camera reads better than a top-down shot ("shoot from the left, not from below", Q6); no tail drift like zoom 2.6 to 2.58 at the end, leave the breathing to the light, not the camera (R1) |
| Lights off | Outside the pool multiply 0.90 to 0.94 (≈6-10% brightness) | <0.8 reads as "a dimmed page", not a theater; >0.96 makes neighboring cards vanish and loses the "inside a page" context |
| Spotlight | 3 intermediate stops (4 to 28f), pool radius 400 to 300, +6% pulse on lock; soft-light warm white 0.24; swaps to card-shaped light after the lock | A round pool over the card goes dark at both ends and blows out in the middle ("a flashlight on a page"); light the hero card edge to edge with a soft card-shaped hole. The intermediate stops make "random searching" believable |
| Volumetric shaft | Source (pool.x+420, -720), shaft width 0.6x pool; screen 0.34 to 0.06 vertical gradient | A source too close reads as a flashlight; a shaft too wide smears into the pool |
| Action arc | rise 10f (bezier(0.2,1.25,0.3,1) overshoot), then hover 58f (sin bob amplitude 4px period 40f, z=110px·lift), then reseat 18f, touchdown press 0.997 | Lock to touchdown ≈108f≈3.6s. Texture shots need to "slow down to 3 seconds" (R3); first versions are almost always too fast |
| Outline beam | lap1 68 to 82f (strokeWidth 5+2.5 two layers), lap2 88 to 108f (3.5+1.75, overall opacity 0.62); strokeDasharray "0.16 1" driven by dashoffset | Two laps at different speeds read as "continuous scanning"; one lap is a blink. The beam goes to the hero only, once (Q4) |
| Two-layer shadow | Offset lower left `-10·lift, 10·lift …, -36·lift 48·lift 90·lift`, grows with height | If the shadow does not grow with height, the float is not believable; the direction must match the light source |

## Sound
Throwing the breaker gets a low light-clunk (f2), the lift gets whoosh-big (f56 in this demo; f127 in the template film), the beam scan gets sparkle (f68), and the reseat gets transition-snap (f142). Lift, light effect and settle each have their own sound (S2, S4).

## Known pitfalls
- A multi-card group dance cannot carry the first impression of an opener (Q5). The opener was torn down and rebuilt several times before it converged on a single card; start the draft directly from a single hero + a complete action arc.
- In the push-in close-up the text on the card blurs. The root cause is texture rasterization resolution, not DoF. See aesthetic guideline Q2 for the matching technique.
- Per-card glint flashes were rejected twice ("not every card needs to flash", Q4). Light effects go strictly to the hero only.
- The dark layer for the card-shaped light must be in page space (inside PageCam, with translateZ between the page and the card). A screen-space mask cannot keep up with the perspective and the card's lift. The card needs translateZ of at least +2px, or after reseat it is coplanar with the dark layer and flickers.
- The right edge of the annotation's dark backing pad must stop before the card's left edge, or it presses a dark wedge into the left side of the card face.
- If the annotation is drawn inside PageCam below the lighting layer, the lights-off multiply dims it into gray text along with everything else. Draw the annotation layer separately with the same camera, above the lights.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/spotlight-hero-card/SpotlightHeroCard.tsx (derived from frames 82-220 of template/src/aifl/live/SceneOpen.tsx; changed to the dark theater version in round two)
