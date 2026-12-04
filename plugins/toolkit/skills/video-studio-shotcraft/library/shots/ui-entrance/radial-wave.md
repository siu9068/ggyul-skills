---
id: ui-entrance/radial-wave
name: "Radial Wave"
summary: "A 17×9 dot grid lights up staggered by Euclidean distance from the wave source, each dot overshooting to scale 1.5 before settling to steady-on; after the first wave finishes, a second bright blue pulse travels inward from the outer ring back to the center."
use: "The \"system powers on\" beat of a product or brand opening; also an establishing shot for data grids, node maps, or coverage stories."
duration: "about 3.8s (114f@30fps)"
energy: 4
tags: [dot-grid, wave, power-on, pulse, stagger]
---

> Energy: one burst at the start; after the wavefront passes it turns into a steady-on, low-energy base.

## Intent
Turn the static fact "many dots exist at once" into the dynamic fact "energy spreads from one source to all of them." The viewer does not see a dot chart; they see a power-on: the center lights first, the brightness pushes outward like a ripple, and once it has passed the whole grid stays steady-on, laying the base for whatever comes next. The second, reversed wave is an acknowledgment that tells the viewer this system responds.

## Motion essentials
- The grid is 17×9, 153 dots. Dots are positioned by percentage (`left:(c+0.5)/COLS`), so changing the row/column counts needs no coordinate recalculation. Each dot precomputes a normalized distance `dist = hypot(c-cx, r-cy) / maxD` (maxD = hypot(8,4)).
- First wave: `seg(t, dist*0.35, dist*0.35+0.18, E.outCubic)`. The start is delayed linearly by distance (the outermost ring is delayed 0.35), while each dot's own travel is a constant 0.18. The wavefront comes from "staggered starts," not changing speed.
- Each dot's scale is not a plain 0 to 1 but `w1*(1+0.5*sin(w1*π))`: it swells to about 1.5 midway and returns to 1. The sine envelope puts the overshoot in the middle of the travel, not at landing.
- Second wave: `seg(t, 0.62+(1-dist)*0.25, +0.15)` flips the sign of the offset (outer ring moves first) and uses `sin(w2*π)` as a pure pulse, adding a 0.8 scale increment and a 0.25 opacity increment. It leaves no state once it passes.
- At the pulse peak (`pulse2 > 0.3`) the color hard-cuts to `#b9f2ff` with a `0 0 12px #7fd8ff` glow. Only the second wave glows; the first wave is a constant `#6c8cff` throughout, so the two waves never visually merge into one event.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Grid size | COLS=17 / ROWS=9 (153 dots) | Dot count sets the wavefront's "resolution"; under 8 columns the distance steps are too coarse and the wave reads as three or four concentric rings jumping |
| Wave speed factor | `dist*0.35` | This 0.35 is the inverse of wave speed: larger makes the wave slower with a longer tail; >0.5 and the outermost ring does not light until past the film's halfway point |
| Single-dot travel | 0.18 (≈21f) | Sets the wavefront's thickness; <0.1 the front is sharp like a scan line, >0.3 the whole field lights almost at once and the spreading feel is gone |
| Overshoot amount | `1+0.5*sin(w1*π)` to peak 1.5 | The 0.5 coefficient is the amount of "one bounce"; without the sine term it is a flat 0 to 1 fade-in, >0.8 and dots overlap their neighbors |
| Second wave | Start `0.62+(1-dist)*0.25`, window 0.15, amplitude 0.8 | 0.62 is the breath between the two waves; moving it earlier than 0.5 overlaps the tail of the first wave and reads as a mess of flashing |
| Steady-on base | `opacity = 0.25 + w1*0.5 + pulse2*0.25` | 0.25 is the presence of unlit dots; set it to 0 and everything outside the wavefront is black, so the grid's "scale" is not conveyed |
| Highlight threshold | `pulse2 > 0.3` switches color + glow | The lower the threshold, the longer the glowing segment; this is a hard cut, not a gradient, so a threshold near 0 shows an obvious on/off jump |

## Known pitfalls
- The wave source is hard-coded at the geometric center (`cx=(COLS-1)/2, cy=(ROWS-1)/2`). To start the wave from a corner or a particular "node," change cx/cy and maxD together, or the normalized distance exceeds 1 and the outermost ring's start is pushed past t=1 and never lights.
- The last frame is not fully still: the center dot's (dist=0) second-wave window is 0.87 to 1.02, so at t=1 it is only 87% through and `pulse2≈0.41` is still highlighted. For a loop or a clean ending, keep the second wave's start within 0.85.
- The dot's `width:10px` and `margin:-5px` are a bound pair (centered by negative margin). If you change the dot size, change the margin too, or the whole grid shifts half a dot toward the lower right.
- There are only two colors (base `#6c8cff` / peak `#b9f2ff`). Switching to brand colors means changing these two plus the glow color, three places in total. The background `#0a0b10` is the precondition for the glow; on a white background these brightness pulses are basically invisible.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/radial-wave/
(RadialWave.tsx)
