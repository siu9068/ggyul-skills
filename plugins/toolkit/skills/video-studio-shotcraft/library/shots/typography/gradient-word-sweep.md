---
id: typography/gradient-word-sweep
name: "Gradient Word Sweep"
summary: "In a tagline on black, a keyword is \"charged\" by a gradient colored light sweeping quickly left to right; characters at the wavefront glow brightest and decay behind it, and once filled, thin magenta lightning links the characters while the whole word breathes with a steady glow."
use: "Charging a single verb or selling-point word in a tagline (Supercharged/faster/AI…); text moments at an energy climax; the slogan frame of a brand film on black."
duration: "sweep charge ~15-20f (must be fast) + steady lightning breathing 1-2s; whole segment 2.5-3.5s"
energy: 5
tags: [keyword, gradient, glow, lightning, effects, tagline]
---

> Energy: a one-word burst; what comes before and after should give way.

## Intent
In a sentence of white text only the keyword gets "electrified": gradient colored light sweeps quickly over its characters left to right,
like energy being injected. It is brightest the instant it passes (the wavefront trail), then decays to a steady state;
once filled, thin linked lightning jumps between characters and the word keeps a breathing glow. Three critical points:
**fast** (sweep charge 15-20f, slower reads as a progress bar), **brightest at the wavefront** (the most recently lit
characters have the strongest effect; without this gradient it is a static gradient clip), and **restrained glow**
(AE-style multilayer bloom but not smeared into a blob; lightning that is thin and sparse is only an accent).

## Motion essentials
- Gradient fill: the keyword is two text layers (white / gradient color), and the color layer is uncovered by
  a mask advancing left to right; the angled mask edge is slightly soft (~8% of word width)
- Wavefront trail brightening: a brightening band ~34% of word width follows the mask front, glow is strongest at the wavefront
  and decays behind it; after the fill ends it fades to steady state over ~10f
- Glow: 4 layers of bloom (large ambient soft light + mid halo + near core + bright core), steady-state opacity
  in the 0.55-0.72 range (tested: the 0.75-0.95 range was rejected as "the bloom is a bit strong")
- Lightning: after filling, thin lightning links the characters, three magenta stroke layers (outer halo 6 / mid 2.4 /
  bright core 1.4), flickering at random positions seeded by mulberry32, sparse and occasional (not a continuous arc)
- Forbidden: no light dots or sparkles moving along with the fill (tested ruling: a following white light dot reads as cheap decoration, removed)
- Blurred glow layers cannot use the text box directly as a mask/clip: blur overflowing the box gets cut into rectangular "box light".
  The demo puts these layers in a box expanded 90px on every side, and converts the mask color stops back to text coordinates with `calc(PAD + (100% − 2·PAD)·x)`
- Demo duration `GRADIENT_WORD_SWEEP_DURATION = 105` (3.5s): the two lines enter offset with blur-slide,
  sweep charge 12 to 30f, from 33f 7 scheduled lightning strikes (the last goes out at ~92f), the whole segment pushes in very slowly 1 to 1.025

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Sweep charge duration | 15-20f | The original footage is "very fast"; >28f reads as a progress bar |
| Wavefront brightening band | ~34% of word width, brightest at the wavefront and decaying behind | No gradient = static gradient; band too wide = the whole word lights up at once with no sense of "injection" |
| Steady-state glow | 4 layers, opacity 0.55/0.55/0.62/0.72 | The 0.75+ range was rejected as too strong; fewer than 3 glow layers reads as flat color |
| Lightning line width | outer 6 / mid 2.4 / core 1.4 @1080p | Doubling it was rejected as "thick"; color leans magenta (magenta 216,60,190 family) |
| Lightning frequency | sparse and occasional (≤2 on screen at once, gaps >8f; demo schedules 7, 1 on screen at once, gaps ≥4-11f) | High frequency reads as an arcing malfunction |

## Known pitfalls
- The demo was tuned on grayscale or placeholder material. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- Three rulings (distilled from the user's word-for-word feedback): (1) no following light dots during the fill; (2) lightning
  must be magenta and thin; (3) bloom should err weak rather than strong, and the wavefront gradient supplies the impact
- Division of labor with type-rhythm-sync: that card is about the beat;
  this card is the energy meaning of "charging" one word, and the word must be the selling-point word of the sentence
- Body text outside the keyword stays plain white and still. If the whole sentence moves, there is no "only this word is electrified" moment

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/gradient-word-sweep/
(GradientWordSweep.tsx)
Original footage source: clickup-30.mp4
