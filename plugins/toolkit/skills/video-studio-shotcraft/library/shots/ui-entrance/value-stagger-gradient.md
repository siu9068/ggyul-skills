---
id: ui-entrance/value-stagger-gradient
name: "Value Stagger Gradient"
summary: "As 16 bars enter, delay staggers time while height, hue, offset, and blur each spread into a value gradient from first to last; the second beat moves the stagger origin to the center and spreads the pulse amplitude again with the center at maximum."
use: "Shots that demonstrate technique or parameterized capability; can also serve directly as the entrance for data, spectrum, or equalizer interfaces."
duration: "about 5.0s (150f@30fps)"
energy: 4
tags: [bars, stagger, gradient, pulse, equalizer]
---

> Energy: the first beat is a continuous spread; the second beat's center pulse is one clear peak.

## Intent
Stagger is usually only used to offset time. This card shows it can also offset **values**: the same index decides both "when it moves" and "how far it moves." The two beats are a controlled experiment: in the first beat the origin is the first bar (the gradient spreads monotonically left to right); in the second the origin moves to the center (the gradient spreads symmetrically around the middle axis). The viewer is not watching two animations; they are watching one recipe with one parameter changed. The on-screen code caption switches to the matching stagger call in sync, stating this outright.

## Motion essentials
- The core tool is an 8-line `staggerVal(i, n, a, b, ease)`: normalize the index to `k = i/(n-1)` then `lerp(k, a, b)`. It is equivalent to anime.js's `stagger([a, b])` value mode, with an optional ease to make the gradient nonlinear.
- Static gradients (written in setup, computed once): hue `staggerVal(i,N,200,320)`, max height `staggerVal(i,N,92,32)`. The 16 bars are born as a ramp from blue to purple and from tall to short.
- Dynamic gradients (used every frame): offset `staggerVal(i,N,46,14)`, blur `staggerVal(i,N,8,2)`. The first bar travels 46px and blurs 8px; the last only travels 14px and blurs 2px. **Within the same entrance, every bar has a different travel.**
- First beat time stagger: `d = i*0.02`, `e = seg(t, 0.06+d, 0.28+d, E.outCubic)`. Starting from the first bar, the 16 bars are spread over a 0.3 window. `opacity = e`, `filter = blur((1-e)*b0)`, `translateY((1-e)*y0)` + height `hMax*e` (anchored at the bottom and grown by height so the rounded corners are not squashed by scaleY). All three are driven by the same e.
- Second beat changes the origin: `distC = |i - 7.5| / 7.5` is the normalized distance to the center, and `w = seg(t, 0.56 + distC*0.13, +0.18)`. The center bar moves first and the wave spreads to both ends; this is `from:'center'`.
- The second beat's amplitude is also a gradient: `amp = lerp(1-distC, 0.06, 0.42)`, a 42% pulse at the center bar and only 6% at the ends. `pulse = sin(w*π)` is a pure pulse, added both to height `hMax*e*(1+pulse*amp)` and to `brightness(1+pulse*0.55)`.
- The code caption is a syntax-highlighted code strip. At t≈0.52 it swaps lines with a vertical crossover over about 5f (the old line moves up and fades, the new line comes in from below), changing from `scale: stagger([1, 0.35])  hue: stagger([200, 320])` to `pulse: stagger([.06, .42], { from: 'center' })`, landing exactly between the two beats.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Bar count | N=16 (`left: 8+i*5.4%`, width 3.4%) | 16 bars give the gradient enough steps; under 8 the gradient reads as "every bar is different" rather than one ramp, over 24 the bar spacing must be recalculated |
| Time stagger | `d = i*0.02` (≈3f per bar, 0.3 total) | 3f is a continuous spread; >0.05 becomes a bar-by-bar roll call and the gradient loses its "whole" feel |
| Single-bar travel | window 0.22 (≈33f, outCubic) | Travel is 0.73x the total stagger, so most of the time ten or so bars move at once; travel shorter than the total stagger becomes one bar after another |
| Height gradient | `stagger([92, 32])`px | A 2.9x difference between first and last is a clear ramp; a ratio under 1.5 does not read as a gradient, over 4 the last bars are too short to see |
| Hue gradient | `stagger([200, 320])` | 120° span (blue to purple); a span under 40° wastes the hue, over 200° wraps back to red and the ramp reads as a ring |
| Offset / blur gradient | `stagger([46,14])`px / `stagger([8,2])`px | These two are the main evidence of "value stagger" in this card; make them constants and the motion immediately degrades into an ordinary stagger entrance |
| Second-beat origin | `from:'center'`, `distC*0.13` | 0.13 is the propagation delay from center to end (≈4f); set it to zero and the whole row pulses at once, making the `from` parameter meaningless |
| Pulse amplitude gradient | `lerp(1-distC, 0.06, 0.42)` | Center 42% / ends 6% is a 7x difference, so the waveform is clear; giving the ends a large amplitude too reads as the whole row swelling together and the center origin is not visible |
| Brightness pulse | `brightness(1 + pulse*0.55)` | A 55% brightening makes the pulse readable on a dark background; this one is deliberately not a gradient (same amplitude for all bars), since too many stacked gradients make it unclear to the viewer which one is the lead |

## Known pitfalls
- The first and second beats butt up against each other: the last bar's entrance ends at `0.28+15*0.02 = 0.58`, while the center bar's pulse starts at 0.56. Adding bars or increasing the time stagger lets the entrance eat into the pulse section and the two beats blur into one event. When adding bars, push 0.56 later.
- The end bars' second-beat window is `0.69→0.87`, followed by about 0.13 (20f) of complete stillness until t=1. That is time for the viewer to see the "final gradient" clearly, not a gap.
- The denominator of `distC`, `C=(N-1)/2`, divides by zero when N=1. `staggerVal` guards this with `n<=1 ? 0`, but `distC` does not; setting the bar count to 1 gives NaN.
- Bar position `left: 8+i*5.4%` and width `3.4%` are hand-fitted for N=16 (the last bar's right edge is 8+15*5.4+3.4 = 92.4%). Changing the bar count requires recalculating both percentages, or the bars overflow or bunch up on the left half.
- The caption is an anime.js API call string. It is essentially a **technique explanation**, not content. In a real film, either replace it with a meaningful title or remove it; otherwise the viewer is reading code.
- The 16 small dots at the bottom (`bottom:17%`, opacity .35) are static decoration and take part in no animation. Their `left` offset of `+1.2%` is a centering amount hand-matched to the 3.4% bar width; change it together with the bar width.
- Dark background (`#0a0b10`) + high-saturation bars (85%/66%) + 12px glow are one set. In a light theme both the glow and the brightness pulse stop working; express the pulse with saturate or shadow instead.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/value-stagger-gradient/
(ValueStaggerGradient.tsx)
