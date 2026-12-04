---
id: rhythm/speed-ramp-freeze
name: "Speed ramp freeze"
summary: "A rhythm technique built on nonlinear frame-number remapping: freeze and annotate (flow, freeze with a circled note, unfreeze)."
use: "Stopping on one key point in a card stream or long pan \"so people can look\"; tutorial explanations, review contexts."
duration: "freeze-annotate 158f total (about 5.3s, freeze section 67f, >=45f)"
energy: 4
tags: [speed-ramp, freeze-frame, annotation, time-remap, motion-blur, rhythm]
---

## Intent
Constant-speed flow reads as PowerPoint (R2), and fast flow throughout leaves the viewer unable to grab the key point (R3). Freeze-annotate simply stops in the middle of a motion: a marker circles the key point, then it moves on. The technical root is frame-number remapping (slope = rate); the meaning is "pause the lesson and mark the key point".

## Motion essentials
- The source animation is constant speed; output frames apply a nonlinear remap to source frames (slope = rate): flow section slope 1 (26px per source frame), freeze section slope 0, unfreeze section smootherstep. **Blur is linked to rate**: directional blur by the actual post-remap speed (Polish SpeedBlur, no filter when |v|<8px/f), the freeze section renders clean. CameraMotionBlur multisampling tints page textures, so this card does not use it.
- Freeze section slope = 0 (instant switch, no ease-in: the freeze must be crisp). The freeze frame signals "pause pressed": shutter white flash 3f, viewfinder corners pop in around the whole frame, timecode switches from running LIVE to PAUSED and stops. An accent-color marker draws one superellipse stroke in 10f (stroke-dashoffset, 1.08 loops, the stroke end left open) around the target + arrow shaft 6f + arrowhead 3f to make the point, with feTurbulence (scale about 6) for hand-drawn jitter, then a line of 68px bold annotation + hand-drawn underline + signature. The unfreeze section uses smootherstep (ease-in start) to cover one card in 22f, average slope >1 to make up the time; the ink fades over 8f, but a comment pin stays on the target card's corner and leaves with the card.
- The target card aligns to screen center and is "picked up" (lifted + scaled up 3-5% + deeper shadow); the other cards dim / desaturate. At 600px card width, the 2x card texture is downsampled, so any card is sharp (the object of gaze / annotation must be sharp and centered).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| freeze duration | >=45f | Too short and the gaze does not land (R3: slower rather than faster) |
| unfreeze makeup | smootherstep 22f to cover one card (average slope >1) | Too slow an unfreeze drags the whole film; without makeup, the time the freeze ate reads as dead air |
| annotation stroke | drawn in 10f + jitter scale 6 | Too slow looks like a loading animation; without jitter it looks like mechanical labeling |
| pause signal | shutter white flash 3f + viewfinder corners + timecode PAUSED | Without a signal, the viewer cannot tell "freeze" from "lag" |

## Known pitfalls
- Pin SFX to **output frames**, not source frames (the on-screen action happens on the output timeline). Foley slot: the freeze pairs with a marker scratching sound (S4); this card had none when it was promoted to a card, so add it in production.
- Freeze-annotate at most 2 times in a 30s film (restraint principle).
- Parameters were tuned on placeholder footage before promotion to a card. They are not final production values; verify after first real use.

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/speed-ramp-freeze/
(FreezeAnnotateReal.tsx)
