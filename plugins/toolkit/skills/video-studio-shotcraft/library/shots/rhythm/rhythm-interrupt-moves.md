---
id: rhythm/rhythm-interrupt-moves
name: "Rhythm interrupt moves"
summary: "Interrupting the rhythm. jump-cut-punch-in is a three-step jump-cut push-in: the same composition jumps larger three times with no tweening, closing in on the target step by step."
use: "Using \"breaking continuity\" itself as a rhythm device: a jolting push-in (A); complements beat-cut-moves (cut-point layout)."
duration: "A 135f, about 4.5s"
energy: 3
tags: [jump-cut, punch-in, zoom, rhythm, focus]
---

## Intent
The library's rhythm cards all govern "how to cut, how densely". This card governs **how to break**. The viewer expects continuity, you break it on purpose, and the way you break it is the expression. A is a spatial break: the same composition jumps larger three times with no tweening (1x to 1.6x to 2.6x), the jolt of a Godard jump cut. It carries more of a "look here, closer, this is it" command than a continuous push-in. Suited to forcing focus on a metric.

## Style options
| Style | How | When to use |
|----|------|------|
| A jump-cut-punch-in | transform-origin pinned to the target center, three-step scale staircase jumps (zero tweening), each jump gets a 2f darkening pulse as a tick | Closing in on a core metric step by step; documentary-style fixation |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A jump steps | 1.0 to 1.6 to 2.6, each hold >=35f | A step ratio <1.5x reads as the picture shaking once |
| A tick | from the jump frame, 2f full-frame pulse at brightness 0.92 | A jump cut without a tick reads as a dropped frame |
| close | final step >=45f of true stillness | For interrupt types, give the hold after generously |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- Both this and speed-ramp-freeze touch the "timeline"; a single shot can have only one time manipulator.
- The three steps must share the same origin (pinned to the target center). Recomposing at each step makes it three shots, not a jump cut.
- Strongly sound-dependent: one tick per jump (sound-design §4.5).

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/rhythm-interrupt-moves/
(JumpCutPunchIn.tsx)
