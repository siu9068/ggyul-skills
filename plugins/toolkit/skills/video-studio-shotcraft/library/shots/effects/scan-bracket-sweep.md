---
id: effects/scan-bracket-sweep
name: Scan bracket sweep
summary: A document pops into the center, L-shaped viewfinder brackets drop onto its four corners, and a scan light band with a gradient trail sweeps back and forth over it 5 times. The document stays still the whole time; only the light reads it.
use: Process shots for "parsing/validating this content"; capability demos for document products; the middle of an upload-to-analysis flow.
duration: "about 5.0s (150f@30fps)"
energy: 2
tags: [effects, scan-line, viewfinder-brackets, document, analysis]
---

> Energy: Medium-low (mechanical, restrained; all the rhythm is in the breathing of the back-and-forth sweep)

## Intent
Make the viewer understand "this thing is being read line by line by a machine". The viewfinder brackets first frame the target (announcing the object
of inspection), then the scan light band sweeps back and forth across the whole thing (announcing the inspection process). The crux is that **the document itself stays completely still**:
once the document moves too, the viewer cannot tell "being inspected" from "loading".

## Motion essentials
- Document `seg(0→0.11, outCubic)` pops from scale 0.86 to 1, opacity runs `dp*3`
  to reach full brightness early, so it lands before the scale finishes: first "it is there", then "it is settled"
- Four 34px L-shaped corner brackets land one by one with `i*0.022` stagger, 0.055 each,
  moving 8px inward along the diagonal from outside (overshoot easing, about 8% light overshoot before settling)
- Scan window `t 0.17→0.95` strictly linear, cut into 5 passes; within each pass `inOutSine`,
  slow at both ends and fast in the middle, with the last 12% a complete pause (`local=(raw-pi)/0.88`)
- Light band = 1.2px indigo core + 10px symmetric soft glow + trail; trail up to 82px, `SCAN .2→0`
  multiply, length scales with scan speed (shrinks to 0 at the end-of-pass pause, so there is no jump on direction change); direction flips with `dir`:
  moving down it hangs above the band, moving up it hangs below, and the gradient reverses in sync
- Table rows the core passes are lightly lit (row background SCAN 9%, Gaussian falloff). The light reads, the document does not move
- The whole light band is clipped in an `overflow:hidden` layer with the same 10px corner radius as the document,
  fading in over `0.16→0.20` and out over `0.93→0.99`

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Document pop | scale 0.86 to 1, t 0 to 0.11 outCubic | A start value below 0.8 becomes "flying in from far away"; the pop must be small to feel like UI |
| Viewfinder brackets | arm length 34px, round-cap stroke 1.6px, outset −7px; stagger 0.022 / 0.055 each | All four corners at once reads as a static border; a 0.022 offset is enough to read "landing one by one" |
| Pass count | PASSES=5, window t 0.17 to 0.95 linear | 3 passes are not enough to read as "back and forth"; 7 or more makes each pass too fast within 5s |
| In-pass easing | inOutSine + 12% pause at the end | The pause is the breath that says "this pass was read"; remove it and it becomes a constant-speed pendulum |
| Light band | 1.2px core + soft glow + ≤82px trail SCAN .2 to 0 (multiply) | A line too thick (>4px) reads as a mask edge rather than light; a black/gray trail reads as dirt |
| Trail direction | moving down top:−tail / moving up top:0, gradient flips together; tail scales with speed | Flip only one and the trail runs ahead of the motion, reading as "the light is sucking backward"; a fixed-length trail jumps wholesale to the other side on direction change |
| Clip layer | same 10px corner radius as the document, overflow:hidden | Leaking outside the document means "scanning the frame" rather than "scanning the document" |

## Known pitfalls
- The light band must be clipped within the document bbox, with corner radius matching the document. Leaking even a little loses the meaning of "scanning
  this document"
- The trail's `top` and the gradient direction are written in two independent places; when changing scan direction both must change,
  and missing one produces the unphysical look of "the trail in front"
- The brackets' 34px arm length and −7px outset are tuned for a 300×178 document; when swapping in a real screenshot,
  recompute for the new size. An arm longer than 1/4 of the short side covers the content
- Two color variables: INK (brackets + body text) and SCAN (core + soft glow + trail + row lighting); to reskin, change only these two

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/scan-bracket-sweep/
(ScanBracketSweep.tsx)
