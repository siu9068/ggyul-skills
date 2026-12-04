---
id: outro/logo-shrink-wordmark-lockup
name: "Logo shrink to wordmark lockup"
summary: "A large notched neon ring quickly collapses into a small solid white O at center, swaps to the video-shotcraft mark on the overshoot brake, the icon shifts left to make room, wordmark letters slide in one by one to complete the lockup, and an accent-colored tagline closes."
use: "End-card brand lockup; gathering full-screen graphic energy down into a standard \"icon + wordmark + tagline\" lockup."
duration: "about 4.4s (132f@30fps; collapse 0.1-1.2s, make room 1.5-2.1s, letters 2-2.7s, tagline 3.2-3.7s)"
energy: 3
tags: [logo, lockup, wordmark, outro, neon, scale]
---

## Intent
The "stamp" move at the end of the film. A full-screen neon ring collapses with its energy into a small icon, heals its notch, and turns pure white (from performance state to standard state). Then it settles step by step following brand lockup rules: the icon makes room, the wordmark enters, the tagline closes. The viewer sees the brand "come to rest" out of motion.

## Motion essentials
- Main collapse curve: scale 5.4 to 1 (t=0.02-0.28, inOutCubic), with a `sin(π)*0.06` overshoot brake layered at t=0.26-0.37. At the moment it lands it swells 6% then settles back: "hard stop with inertia".
- Notch healing and color change run on the same track as the collapse (t=0.10-0.28): the neon glow layer fades out, the stroke switches from #dfe9ff to #fff halfway, and a solid white O fades in. All three layers crossfade during the shrink, so it is already a clean white mark when it lands.
- At t=0.24-0.32 the white O crossfades into the video-shotcraft mark (reversed-out version, on the same beat as the brake and shockwave; it is already at final size when swapped). The ring rotates in an inner layer; the outer layer holding the mark only scales and never rotates, so the bevel angle never changes.
- At t=0.34-0.47 the whole icon shifts left to make room (inOutCubic, -90.5px = half the full lockup width minus half an icon), clearing the right side of the center axis for the wordmark.
- Wordmark `video-shotcraft` (15 characters, 22px / 700, all lowercase) slides in with stagger `0.46 + i*(0.24/15)`: opacity 0 to 1 + translateX 8px to 0, each 0.10 long, outCubic.
- The tagline is the brand short line `FRAME MOTION. CRAFT THE SHOT.` (accent color `ACCENT`, 12.5px, wide tracking), fading in as a whole line at t=0.72-0.84, not letter by letter. It sits one level below the wordmark.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| collapse range | scale 5.4 to 1 | The starting multiplier decides "how full to how small"; <3 lacks impact, >7 the initial state blurs off-frame |
| brake overshoot | +6%, sin envelope 0.26-0.37 | Remove it and it reads as a hard freeze; >10% turns to jelly |
| healing window | 0.10-0.28 (synced with collapse) | Healing must finish before landing; still changing color after landing reads as "not ready" |
| shift to make room | -90.5px (derived from `WORD_W`/`GAP`/`ICON`), 0.34-0.47 | Nearly seamless with the first letter entry (0.46); a wider gap creates a "waiting" feel |
| letter stagger | `(0.7-0.46)/n` (15 characters = 0.016 per letter), each 0.10 long | A short 5-letter word can loosen to 0.035 per letter; with many letters, back-calculate the gap with `(0.7-0.46)/n` so all start before 0.7 |
| tagline entry | 0.72-0.84 whole-line fade | Deliberately not letter by letter: the tagline is a footnote, not the lead; swap the `ACCENT` constant for the project color |

## Known pitfalls
- `WORDMARK` = `BRAND.name`, tagline = `PITCH.en.motto`. When changing the brand word, the letter stagger rhythm depends on character count (already back-calculated automatically). When the tagline length changes, adjust tracking too, or the wide-tracked layout will overflow or look too sparse.
- The icon has a two-layer "performance state to standard state" structure: the SVG double-arc notched ring (glow/color) heals into a white O, then crossfades into the video-shotcraft mark on the brake (clean state, no glow). When using a different logo, likewise do not let the logo rotate with the ring.
- The shift amount is coupled to the wordmark width: `WORD_W` is the measured width of the wordmark row (re-measure when changing font or size). `SHIFT` and the letter row's left edge `ROW_LEFT` are both derived from it so the whole lockup stays centered.
- There is no loop-back design after the close. Use it as the last shot of an outro; if you need a loop, add a 1s still after t=1.

## Reference implementation
upstream: repos/video-shotcraft/demos/outro/logo-shrink-wordmark-lockup/
(LogoShrinkWordmarkLockup.tsx)
