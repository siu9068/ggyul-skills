---
id: outro/grain-dissolve
name: "Grain dissolve"
summary: "A full line of text bursts into boiling grain noise while a hatched selection box appears; the noise cloud quickly condenses into a larger glowing short wordmark, and displacement decays to zero for the freeze."
use: "Closing \"XX. Now Live\" launch announcements; an energy-gathering beat that compresses a long sentence into a short brand mark."
duration: "about 2.0s (60f@30fps; grain-out 0.26-0.56s, condense 1.2-1.42s, solidify and settle to close)"
energy: 4
tags: [typography, svg-filter, noise, dissolve, wordmark, launch]
---

## Intent
Film "one sentence boiled down to one word" as a physical event. The sentence first destabilizes and boils into grain (information breaking apart), the selection box hints at "being selected and extracted", then all the grain energy collapses toward the center into a larger, brighter short wordmark. What the viewer reads is "all of this comes down to this".

## Motion essentials
- The filter chain is the only engine: `feTurbulence` (fractalNoise, baseFrequency 0.9 to 1.3) + `feDisplacementMap` (scale 0 to 52) + `feGaussianBlur` (0 to 1.1px), all three driven by the same `burst` curve (t=0.13-0.28, outCubic).
- The noise "boils" because `seed = floor(t*46)` swaps the seed every frame. Each frame is a new noise map, so the grain never sits still.
- Crossfade at t=0.60-0.71: the full line (26px) fades out and the short wordmark (44px bold) fades in. Both share the same filter, so the swap happens at peak boil and the viewer never sees the text change.
- At t=0.68-0.90 the `lock` curve pulls displacement scale and blur back to 0, and the grain "solidifies" into crisp letterforms.
- White glow in three stages: weak 0.3 light during grain-out, peak 0.7 on condense, fall back to 0.45 after t=0.88. Inside the filter chain, two layers of cool white bloom, "tight glow + wide glow" (feGaussianBlur to feColorMatrix to feMerge, radius about 4-33px), breathe in sync. The SVG is rasterized at native 1920x1080 so the grain stays fine.
- The hatched selection box (45 degree line array + pixel checkerboard handles on the four corners) rises with the burst and is removed at t=0.55-0.64. It exits before the condense so it does not compete with the subject.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| displacement scale | peak 52 | <30 is just "slight fuzzy edges"; >80 scatters grain until the outline is unrecognizable. "Faintly legible" is the floor for the grain texture |
| baseFrequency | 0.9 to +0.4 | Higher means finer grain; below 0.5 it becomes large-block warping, not "sand" |
| seed swap rate | floor(t*46), 46 times in 2s | Lower rates reveal repeating noise maps; keep the swap rate at >=20 per second |
| grain-out window | 0.13-0.28 (outCubic) | The clean text hold for the first 0.13 is "normal before destabilizing"; cut it and there is no contrast |
| condense crossfade | 0.60-0.71 (inOutCubic) | The text swap must finish inside the peak-boil section; earlier and the two lines show as a double image |
| glow envelope | burst*0.3 + cond*0.7 - settle*0.45 | The condense peak is the hit point, put it on a BGM accent; do not fall back to 0, leave a soft "afterglow" |

## Known pitfalls
- The demo copy is `{ video-shotcraft. Now Live }`, condensing into the `video-shotcraft` wordmark (all lowercase). When swapping in a project's short mark, change both `<text>` lines: the full-line pattern `{ XX. Now Live }` and the short mark XX must refer to the same thing, or the narrative breaks.
- A longer short mark (>6 characters) needs a smaller font size or a wider selection box bw, or after condensing it overflows the box and the visual center shifts. For its 15-character brand name, the demo shrinks the full line from 33px to 26px and the short mark from 54px to 44px, and widens the landing range of stray grains to the wordmark face.
- `feDisplacementMap` performs poorly in Safari. This card is a 2s short beat so that is acceptable; measure the frame rate if you make it longer.
- The selection box exit (0.55-0.64) must come before the condense finishes (0.71). If the box stays after solidifying, it reads as "not done selecting yet", which inverts the meaning.

## Reference implementation
upstream: repos/video-shotcraft/demos/outro/grain-dissolve/
(GrainDissolve.tsx)
