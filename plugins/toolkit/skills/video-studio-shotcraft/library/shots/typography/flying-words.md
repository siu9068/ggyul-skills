---
id: typography/flying-words
name: "Flying Words"
summary: "22 keywords are laid out by golden angle on a flattened ellipse cross-section and fly along the z axis from far away past the camera, with opacity following a [0,1,0.5,0.2,0] life curve, running 2 full cycles that loop seamlessly."
use: "Animated background for keyword clouds or capability lists; an \"information volume\" base layer for openers and closers; transitions that need a sense of flying through depth."
duration: "about 6.0s (180f@30fps, 2 full cycles, loops seamlessly)"
energy: 5
tags: [keywords, 3d, tunnel, background, loop, depth]
---

> Energy: full-screen continuous 3D motion, the frame is never still.

## Intent
The clumsiest way to list keywords is to stack a static word cloud on one screen. The word tunnel **spreads the same set of words over the timeline**:
born far away, growing from small to large, brushing past the lens and vanishing. Viewers only ever read three to five words, but the subjective sense is
"lots of words". It is a background layer, not a lead layer: the camera stays put and the elements move, so a title
or UI laid over the foreground does not clash at all. Swapping the whole word list for project keywords is enough; not one line of motion logic changes.

## Motion essentials
- Perspective (in 480 design coordinates) `perspective:1100px`, words advance linearly along z from **-1750 to 800px**. Positive values pass through
  the camera plane, which is what gives the "brush past". The demo is drawn at native 1920, with the whole set of values ×4: P=4400, z −7000 to +3200,
  projection computed by hand as `s = P/(P−z)` (point-for-point equivalent to CSS perspective)
- Layout by golden angle: `a = i·2.39996 + rand(i·7+1)·0.8`, radius `r = 82 + rand·165` (native ×4: 330 + rand·660),
  y radius further ×0.6 to flatten into an ellipse. This avoids the dead center and keeps a few near words from piling into a lump
- Life curve `OP=[0,1,0.5,0.2,0]` @ `OT=[0,0.25,0.6,0.85,1]`: **full brightness quickly in the first quarter,
  half transparent in the middle, tailing off at the end**. It is more than a fade in and out; dimming the middle is what keeps it from covering the foreground
- Outward spread `drift = 0.5 + u·1.35`: words gather at the center when far and are flung toward the frame edge as they approach,
  stacking with the z advance into real perspective
- Near-end blur: when `u > 0.86`, defocus is added linearly by `(u-0.86)`. Words rushing at the eye get uncontrollably large, and this blur layer hides that;
  the real sense of speed comes from a directional trail by screen velocity (demo: 6 layers of fading text-shadow afterimages along −v, much cheaper than putting
  a full-screen SVG filter on every word); the first 22% of travel at the far end also gets atmospheric haze defocus
- The demo adds two more depth references moving with the same tunnel: 10 flattened elliptical hairline rings (the tunnel wall, thicker and fading out when near) + 56 dust particles drawn as
  radially stretched light-speed streaks (streak length = nearly 2.6 frames of screen displacement); the whole tunnel rolls very slowly by `±2.5°·sin(2πt)` (a periodic function, matching at both ends)
- Foreground: the demo places a static wordmark group at center (mono kicker + 112px title + radial dark scrim), and words flying into the wordmark's elliptical area have opacity pressed to 20%.
  This demonstrates "background layer + foreground title without clashing"; the wordmark is static and the loop stays seamless
- `CYCLES = 2` is a whole number of cycles; the demo uses `t = frame / DURATION` (the frame after the last = frame 0) so it loops seamlessly; each word's phase
  `ph = i/N` is evenly divided and spawns are fully deterministic; a central electric-blue glow `opacity = 0.82 + sin(t·4π)·0.14` breathes twice,
  pinning the visual anchor of "the end of the tunnel"

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Word list | 22 words, font size `20 + rand·16`px (20-36; native 64-120), weight 700 + 6 serif italic words | Word count is bound to the phase `i/N`: <12 words the frame is sparse, >30 words the near ones smear into a mass; random sizes are the source of layering, all one size reads as a decal |
| Depth travel | z −1750 to +800px, perspective 1100 (native ×4) | A farther start (−2500+) makes words too small to recognize; an end that does not pass 0 has no "through", only "flies up to your face and stops" |
| Spread factor | `drift = 0.5 + u·1.35` | Factor <1 sprays every word from dead center like an explosion; >2 they leave the frame early and the tunnel becomes a fountain |
| Life curve | `[0,1,0.5,0.2,0]` @ `[0,0.25,0.6,0.85,1]` | The 0.5 in the middle is there to give way to the foreground; at full brightness all the way it steals from the lead, dropping to zero early empties the tunnel |
| Cycle count | `CYCLES = 2` (must be an integer) | Non-integer means t=1 does not meet t=0, a jump at the loop point; more cycles means each word passes the lens faster |
| Near-end blur | linear defocus from `u>0.86` + directional trail by velocity | Raising the threshold to 0.95 leaves huge words with harsh hard edges; a factor >40 turns the final stretch into color smudges |
| Color | demo (midnight): three cool-white tiers `#f2f5ff/#c3cbe2/#8a95b5` + 4 electric-blue accent words `#86a8ff` (only accent words get glow), electric-blue center glow | Light glowing text on a dark ground is its identity; on a white ground this card simply fails, so a light version needs a full recolor |
| Center glow | ~1040×720 radial gradient, breathes 2 times per clip | Without it the tunnel end has no focus and words look like they fly at random; the breathing frequency must align with CYCLES to stay on beat |

## Known pitfalls
- The demo was tuned on grayscale or placeholder material. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- When replacing the word list, **keep the word count and word length in the same range** (demo 22 words, 4-9 letters each): phase is
  evenly divided by `i/N`, so changing the count scales the whole density; Chinese words are more than twice as wide as English,
  so switching to Chinese keywords requires lowering the font size too, or the near words fill the whole frame
- `CYCLES` must be an integer, or the ends do not meet. This is the only precondition for this card's seamless loop;
  to tune pass speed, add or subtract whole numbers, never change it to a fraction
- Background layer only: the life curve drops to 0.5 in the middle precisely to give way to the foreground; treating it as the lead
  (cranking brightness to full) reads as clutter
- Dark ground only: `text-shadow` glow + radial vignette are half the effect; on a light ground the words smear into
  dirty spots; all 22 word elements stay mounted in the DOM the whole time (not destroyed and rebuilt), only transform/opacity change;
  when porting to Remotion keep this structure, do not switch to adding and removing nodes per frame

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/flying-words/
(FlyingWords.tsx)
