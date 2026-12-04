---
id: effects/fui-hud-moves
name: FUI HUD moves
summary: 'FUI/HUD reticle lock: in reticle-lock-on, a viewfinder made of four L-shaped corner marks flies in from off screen, overshoots, springs back, and locks onto the target.'
use: Any "look here" target callout (replaces arrows and red circles, without freezing the frame).
duration: "2-3s (demo 90f)"
energy: 4
tags: [effects, ui-entrance, hud, reticle, lock-on, callout]
---
> Energy: medium-high (the lock frame is the hit point)

## Intent
A motif from sci-fi fictional interfaces (Jarvis/Territory) that can be made neutral: capture in motion. Four L-shaped corner marks rush in from off screen, overshoot and spring back, then "click" onto the four corners of the target element and pop a label. Division of work with freeze-annotate: that card freezes the frame to annotate, this card calls out the target while things keep moving.

## Moves
| Move | How | When to use |
|----|------|------|
| A reticle-lock-on | The four L corners = four mirrored copies of the same rectangle; fly-in (10f out cubic) and shrink (2.2× to 0.94× to 1 overshoot and spring back) are decoupled; on the lock frame the target brightens slightly and the label pops out with back easing | Target callouts; land it on a strong sound beat |

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Fly-in travel | Rush in from ≥1000px off screen | Short travel reads as "corner marks appear", not "pouncing in" |
| Overshoot | Shrink past to 0.94× then spring back to 1 | Without overshoot there is no "click" of locking on |
| Lock frame | Target white overlay quick flash 0.55 then holds at 0.28 + label pops on the same frame | If the brighten and the label are on different frames, it falls apart |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. The parameters are a tuning starting point, not production-final, and must be re-verified against real footage on first real use.
- At most 2 per film: repeated use reads as a military template. The two locks must be on different targets.
- Sound: one "click" on the lock frame (a mechanical click, not a game UI sound, within the S1 boundary).

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/fui-hud-moves/
(ReticleLockOn.tsx)
