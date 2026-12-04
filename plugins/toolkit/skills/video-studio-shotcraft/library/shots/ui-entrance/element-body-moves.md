---
id: ui-entrance/element-body-moves
name: "Element body moves"
summary: "Element body feel, contact-shadow-lift: as a card lifts off the surface, its shadow on the table grows larger and fainter in sync, so the shadow proves the paper has left the table"
use: "Adds \"the body is changing\" on top of \"the position is changing\": gives a called-out card evidence that it is hovering; pairs with 2.5D camera moves and one-by-one call-outs"
duration: "A: 150f, 5s"
energy: 2
tags: [contact-shadow, lift, depth, 2.5d, hover, call-out]
---

## Intent
All the motion cards in the library deal with "position changing": fly-in, slide, bounce, and the element itself stays a rigid body.
This variant handles **the body changing**: it gives hovering a believable piece of evidence. As the card lifts, the shadow directly below grows larger and fainter in sync;
the paper leaves the table. It is the physical cue the staging principle lays down for 2.5D camera moves. Difference from CameraMotionBlur:
shutter drag belongs to the camera, lifting off the surface belongs to the body.

## Choosing a variant
| Variant | Method | Use |
|----|------|------|
| A contact-shadow-lift | On a table seen from an oblique overhead (rotateX 24°→20°), the card moves along its normal translateZ 96px + scale 1.05; the shadow is two independent bodies lying on the table at z=0 (contact core + ambient shadow) that grow larger, softer, fainter, and shift toward the side away from the light as the card lifts; a called-out card drops back 8f in-cubic + a 2f slight press catch, and the final selected card springs up and stays in the air | Emphasis for one-by-one call-outs; a lift-off setup for 2.5D sections |

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| A lift amount | 2D: −28px + scale 1.08; 2.5D oblique overhead: translateZ 96px + scale 1.05 (visible screen displacement 40-50px) | Locked by ruling: visible screen displacement <12px is forbidden (see Known pitfalls) |
| A shadow | Separate div (2D uses an elliptical radial gradient; 2.5D uses a rounded rectangle the same shape as the card + blur): contact core α 0.32→0.14, blur 3→25px; ambient shadow α 0.09→0.22, blur 14→54px, offset toward bottom right; the card itself has no outer shadow | A box-shadow travels with the card and cannot give "the shadow stays on the table" |
| A landing | scale 0.99 catch for 2f, then 5f rebound to 1 | Without the slight press it reads as drifting down, with no weight |
| Ending | the last selected card hovers ~50f | To loop, make the last card drop back the same way |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material; the parameters are a tuning starting point, not final production values.
  Validate against real material on first real use
- A small-amplitude increase ruling for A: the original 8px lift was not perceptible, and only passed when raised to 28px. In real use never tune it back below 12px; better not to use it than to use it weakly
- A lifts only one card at a time: if two leave the table at once, viewers cannot find which one is being called out (P4)
- Sound: a light inhale on lift / a soft set-down on drop (sound-design §4.5)

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/element-body-moves/
(ContactShadowLift.tsx: three video-shotcraft shot recipe cards "Pick your shot." on a porcelain table seen from an oblique overhead, sweep, sweep, select; the selected card is the Logo sting card with the mark)
