---
id: ui-entrance/carousel-3d
name: "3D carousel"
summary: "8 cards in a ring rotate one full turn (constant base speed plus a stepped dock every 45°); each card only orbits around Y and billboards outward, and two same-facing texture layers with backface-visibility:hidden keep every card upright at all times; the front card lights up and the caption under the ring changes with it, while the camera stays fixed at a shallow downward angle"
use: "Looping showcases of portfolios, template libraries, or integration lists; background plates or landing-page heroes that need a seamless loop"
duration: "About 5.6s (168f@30fps)"
energy: 3
tags: [carousel, 3d, ring, loop, billboard, gallery]
---

> Energy: steady-state motion that can loop forever; a dock every 45° gives the beat.

## Intent
The easiest way to show "a set of things" is a horizontal slide, but a slide has a start and an end. A ring does not: it loops
naturally, and viewers never feel it has "finished" no matter how long they watch. What this card really solves is the point where ring carousels
most often break: the back of the card. The fix is double-sided textures facing the same way, so seen from inside or outside the ring it is the same upright card, and in a full turn
no frame shows mirrored or upside-down content.

## Motion essentials
(Demo version: a lime-on-graphite dark video-shotcraft shot recipe gallery, cards 340×460, radius 700px, native 1920×1080 coordinates)
- Ring placement is one line: `transform: rotateY(i*360/N) translateZ(RADIUS)`. First rotate to the card's
  azimuth, then push out by the radius along the new Z axis. This one step does both layout and billboarding: the card normal points outward by construction.
  The card that reaches the front is pushed out another 44px along its normal (translation only, no rotation), which reads as "selected" when it docks
- The ring rotation lives on the parent: `ring.transform = rotateY(-spin)`; the card's own transform only has placement terms.
  **Cards never rotate around X or Z**, which is the basic guarantee that they "always stay upright"
- The rotation angle is not strictly constant: `turn = 0.5·f/168 + 0.5·stepPart(f)`, and `stepPart` takes one step every 21f (8f dock + 13f smooth move).
  The constant base keeps the ring always moving (loop steady state); the stepped layer gives a "push, then dock" every 45°. 8 steps × 21f = 168f is exactly one turn,
  at f=168 turn=1, and the first and last frames match pixel for pixel
- Double-sided same-facing textures: front and back use **the same card face**, back adds `rotateY(180deg)`,
  and both layers set `backface-visibility:hidden`. From outside the ring you see front, from inside you see back, and both
  face the same way. With only one layer, you would see mirrored text when the card goes to the back of the ring
- Front highlight: `hl = smooth(1 - |azimuth|/26°)` drives the fluorescent stroke, graphic color (graphite gray interpolated to fluorescent yellow-green), and the push-out.
  The caption under the ring (mono index + 72px name) scrolls up in a clipping window with the stepped layer to change text, and freezes when docked
- The camera is fixed and never moves: `perspective: 2200px`, ring container `translateZ(-RADIUS) rotateX(-9deg)`.
  The front card sits at z=0 (rasterized at native size, so text stays sharp), and all motion comes from the ring rotation. It is a "gallery", not a "roller coaster"
- Ground: a reflective disc of 2.7× the radius + a 96-tick ring (rotating with the ring) laid flat under the cards with `rotateX(90deg)`. On top of that, a reflection ring mirrored on the ground plane
  with `scaleY(-1)` (8% opacity on the leaf layer + fade mask; opacity cannot go on a preserve-3d container, or the whole ring gets flattened)
- Aerial perspective: by each card's azimuth `(1-cos θ)/2`, a layer of background color is laid over the card face (70% at the very back), so the ring's front-to-back order reads at a glance

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Card count | N=8 (45° azimuth spacing) | 8 cards on a 700px radius do not occlude each other front to back; >12 cards press edges and need a larger RADIUS too |
| Radius | RADIUS=700px (card 340×460) | Radius/card width ≈2 is the density sweet spot; below 1.5× the back cards squeeze through the gaps between front cards and the frame gets messy |
| Speed composition | 50% constant + 50% stepped (21f/step, 8f dock) | Stepped share >70% makes the ring nearly stop at docks and the loop reads as "stuttering"; <30% the dock feel disappears and it is back to flat constant speed |
| Turns | 1 turn for the clip (8 steps) | Both turns and steps must be whole numbers to loop; otherwise the last frame jumps |
| Perspective | `perspective: 2200px` | Fairly flat relative to a 700 radius; below 1200 the near cards blow up and read as fisheye |
| Camera tilt | `rotateX(-9deg)` | Just "slightly looking down", enough to show the ground disc and tick ring; beyond -20° the ring flattens into an ellipse |
| Highlight window | azimuth ±26° | Too wide and two neighbors are half lit, so the hero is unclear; too narrow and the whole ring goes gray mid-move |
| Reflection | 8% opacity, fade starting at 62% | >15% the text in the reflection becomes readable and fights the caption below |

## Known pitfalls
- The steady-state loop is this card's feature and its limit: **it has no beginning and no end**. The stepped docks give a beat, but as a hero shot
  it is still flat. It works best as a background layer, loop material, or combined with foreground text or camera motion
- Every frame resets the transforms of all 8 cards (`rotateY(i*45) translateZ(RADIUS + 44·hl)`). The rotation term is constant;
  only the push-out along the normal changes with the highlight. This makes "the card itself does not rotate" explicit in the code; do not attach the push-out to the rotation
- `backface-visibility:hidden` needs the `-webkit-` prefix in some WebKit builds (the code writes both).
  Without the prefix both faces are visible at once and the card contents pile into a mess
- The card faces are handmade shot recipe card placeholders (mono index + generated graphic + large number + name). In production replace them with real screenshots,
  **and front/back must get the same content**, or the double-sided same-facing premise breaks
- When a card goes to the back of the ring it shows "the front facing away from the viewer" (you are seeing the back layer), so content is always readable, but this also means
  there is no room for a "flip reveal". To do a flip you must drop the backface-hidden approach and build a separate setup
- The dark soft-lit background + graphite card faces + aerial perspective darkening are one set; on a white background, the darkening layer and reflection both need to be reworked
  (blend the darkening toward the background color, drop the reflection opacity to about 5%)
- The caption's "current card" comes from the step index of the stepped layer, not the real azimuth: during a dock the constant base moves the ring about 8.6° further,
  so the front card sitting slightly left is normal. If you change the stepped share, confirm that the highlight window (±26°) still covers this drift during docks

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/carousel-3d/
(Carousel3D.tsx)
