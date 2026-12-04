---
id: typography/countdown-arc-scatter
name: "Countdown Arc Scatter"
summary: "Nine equal-size numbers on a paper dial are laid out tangentially along a large arc; the whole dial sweeps 96°, decelerates to a hard stop, the 5 stops at the top of the arc and slides into place as the first character of the title, the other numbers blur away in place, and the title blurs in word by word with the last word turning the accent color."
use: "Countdown or time-promise copy (\"5 min to install\"); a data reveal beat; short shots on a light background that need a gauge vocabulary."
duration: "about 3.3s (100f@30fps: sweep ~30f + landing 20f + title forms + hold 22f; can be compressed to a 33f single beat at minimum)"
energy: 5
tags: [countdown, dial, number, arc, title, data-reveal]
---

> Energy: a 96° large sweep compressed into ~20 frames, pure impact.

## Intent
Nobody believes "5 minutes to install" written as a static card. The dial sweep puts the number inside a
**range**: 45, 35, 28, 22, 17, 10 sweep past and it stops on 5. What viewers see is
"from a lot down to very little", so the number carries its own argument. After stopping, the "5" does not disappear; it **slides over to become the title's
first character**. One element switches identity from gauge to copy, and that is the most valuable move in this card.

## Motion essentials
- Arc layout: the 9 numbers hang on one shared center (the demo is drawn at native 1920×1080: center (960,1150), R=700, arc top y=450),
  `ang = (i-6)·24`°, position `x = cx + sin·R`, `y = cy - cos·R`, each also `rotate(position angle)`: **tangential layout**,
  the numbers tilt with the arc as if engraved on the dial face; numbers are 112px Helvetica bold tabular, equal size and weight
- Whole dial sweep: first 5f of reverse wind-up +3° (anticipation), then a physical spring 99° to 0° (damping 12 / stiffness 60,
  overshoots 0° by about 2° at ~24f, settles at ~34f). "Decelerate to a hard stop + one needle rebound" is the entire force of "arriving"
- Fade in and out at both ends of the arc: `op = clamp((70 - |pa|)/22)`, zero beyond ±70° position angle, fading in from ±48°.
  **No mask; opacity is computed from angle**, so numbers "rotate into view"
- The "5" at `i=6` is designed to have angle 0 (it stops exactly at the arc top after the sweep), and takes off 2f before the rebound settles: a 20f asymmetric in-out (EASE.swift)
  slides it to the title's first-character slot, with the same curve driving 112 to 150px scale-up and un-rotating to upright. The title's first slot is a fixed-width 0.6em empty space,
  and the flying "5" uses a centered box of the same width, so the landing point aligns strictly with the slot center and no element swap is needed
- The other 8 numbers defocus and fade out in place over 28 to 44f (`blur(out·6)`, **no displacement**; displacement would compete with the "5" slide), clearing the way 4f before the "5"
  takes off; during the fast part of the sweep each number gets directional motion blur by tangential speed (zero once stopped)
- Dial layering: inside the numbers a ring of fine ticks rotates at the same speed as the dial (one tick every 4°, longer at number positions); an accent-color needle hangs on `rot·0.35`
  and follows. **0.35x differential speed**: two rotation speeds create the "dial face + needle" layering; outside, a static hairline arc + an accent-color readout mark at the top
  stay at 35% on the poster after the dial disperses (the title looks like it was read off the gauge)
- Title three words, each `blur((1-p)·10)` + fade in + 0.12em rise, windows 42-56 / 46-60 / 50-66f (overlap = one sentence);
  the last word interpolates from ink to accent color (vermilion in the demo) over 64-76f, the only color event in the shot; below, a mono 34px command line adds one product fact (in the demo it is the real video-shotcraft install command `npx skills add Vincentwei1021/video-shotcraft`; top right is the video-shotcraft wordmark)

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Number sequence | `[45,35,28,22,17,10,5,4,3]`, 24° spacing | Decreasing with unequal steps (45 to 35 to 28…) looks like a real range; an arithmetic sequence reads as a ruler; "5" must be at position i=6 (6 sweep past before it, 2 reserved after) |
| Arc radius | R=700px, center below the frame (arc top y≈450) | Radius sets the curvature: <R/3 frame width squeezes the numbers into a small circle; when the arc is nearly straight the dial feel disappears; the visible arc should span 60-70% of the frame |
| Sweep | wind-up +3° 5f, then spring 99° to 0° (damping 12 / stiffness 60, ~2° overshoot) | Overshoot >4° reads as a spring toy; an inOut stop with no overshoot lacks the crispness of a gauge |
| Visible angle window | `(70-|pa|)/22` (fully transparent beyond ±70°) | 22 is the fade width (about one slot); raising it to 40 leaves numbers half transparent as they enter and exit, muddy; 0 is a hard-cut appearance |
| "5" landing | 32 to 52f (20f, EASE.swift), 112 to 150px, un-rotating in sync | Landing follows the sweep stop directly with no rest; a rest breaks it into two actions; the landing point must be the title's first-character slot (fixed slot width guarantees alignment) |
| Others fade out | 28 to 44f + `blur(out·6)` | The fade starts **before** the "5" takes off, clearing the way first; blur makes dispersal read as defocus, not vanishing |
| Tick differential | needle `rot·0.35`; title word windows overlap about 10f, `blur (1-p)·10`px | The differential is the source of "dial vs needle" layering; 1.0 (same speed) reads as one decal rotating; overlapping word windows read as "one sentence", queued windows read as three words entering separately |
| Last word color | 64 to 76f to accent color | The only color event in the shot; landing it on the last word makes it the sentence's landing point |

## Known pitfalls
- The demo was tuned on grayscale or placeholder material. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- **33f is extreme compression** (motion-lab original: sweep 17f, "5" landing 6f, three words fade in about 5f each); information density is far above the readable limit.
  The demo is stretched to 100f. When changing duration again, scale every time window by **the same ratio** (the ratios were tuned); do not stretch only the sweep
- **Re-estimate title width when changing copy**: the demo centers the title using `TITLE_EM` (the whole line's em width estimated from glyph widths), and the "5" landing point
  derives from the fixed 0.6em first slot. When copy changes, edit only `WORDS` and `TITLE_EM`; the landing point aligns automatically, but the line centering must be re-estimated
- Dial numbers must be **equal size and equal weight** (demo 112px/700): mixed sizes read as data visualization,
  not a gauge sweep
- The angle design of the "5" (i=6 gives ang=0) is the foundation of this card: if you change the sequence length or which number
  is the hero, the hero's `ang` must still compute to exactly 0, or it will not be at the arc top when the sweep stops
- Light background first: warm white paper + ink numbers + a single accent color is where this card's cleanliness comes from; a dark background version
  needs a full recolor (and the blur used for fading out turns gray on dark)
- Sound: the sweep stop and the landing are two closely linked rhythm points (only a few frames apart);
  score them with two short sounds of different timbre (a mechanical stop for the sweep, a light settle for the landing); the same sound twice in a row
  smears into one, for scoring discipline see sound-design.md

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/countdown-arc-scatter/
(CountdownArcScatter.tsx)
