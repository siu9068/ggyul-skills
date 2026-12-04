---
id: opening/brand-ink-open
name: Brand ink open
summary: An ink-line crosshair draws on, the wordmark stamps in letter by letter, a typewriter subline types out, then a full one-second hold before it floats up and dissolves.
use: Brand opener; any title sequence that "establishes the name first, then goes into the product".
duration: "about 2.8s (83f)"
energy: 1
tags: [typography]
---

## Intent
The first beat gives the brand a memory hook: before any product footage appears, the viewer clearly sees and remembers the name. Quiet, with a paper-and-ink texture, and one complete moment of stillness.

## Motion essentials
- SVG crosshair strokes draw on (pathLength dashoffset), vertical first then horizontal, and fade out once drawn.
- Wordmark letterpress letter by letter: scale presses down from large to 1 + blur to 0, and an accent-color (amber in the template film) glint dash flashes under the letters.
- The kicker subline types out character by character, with an accent-color block cursor blinking periodically.
- The full lockup holds still for a full 1 second, then floats up + shrinks + fades out as a whole, handing off to the dashboard.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Crosshair draw | Vertical line 0 to 9f, horizontal line 8 to 18f, fade out 24 to 34f | It must fade out after drawing; a leftover crosshair competes with the wordmark for focus |
| Wordmark per letter | Letter i delay=10+i·3, 12f; scale 1.6 to 1 (origin center bottom) + blur 6px to 0 | "opacity + position/scale + blur to 0" is the film-wide standard entrance trio; without blur it looks hard |
| Kicker typewriter | 0.7f per character (starts 28, done ~43.4), cursor blinks on a 2f period, stops blinking at 74f | 0.7f per character only fits small decorative text; interactive body typing needs 3f per character (compare type-and-filter, which was reworked because the user found it too fast) |
| Brand hold | Frames 46 to 76, a full 1 second | Hard floor: the user called out "stay 1 more second after it appears" in two rounds (R1); shorter than 1s always gets reworked |
| Exit | 7f float up 40px + shrink 12% + fade out | The exit is faster than the entrance; the viewer has already read it, and dragging it out deflates the moment |

## Sound
The brand landing gets transition-soft (at f12 in the template film), and the brand-to-dashboard camera move gets whoosh-fast (f78). SFX are pinned beat by beat to frames and managed in a declarative table (S2). Use a cinematic sound vocabulary, not game UI taps (S1).

## Known pitfalls
- The hold belongs to the moment the wordmark lands, not to an ordinary title card or content card (R1). The hold was once added to an ordinary content card by mistake and quickly rolled back. When "stay longer" feedback is vague about what it refers to, confirm the target before changing anything (P3).
- The opener's energy must start low: the film's energy curve is a low opening, a building middle, and a peak at the outro. Showing off in the opener crushes the climb that follows (compare the energy curve requirement in Q8).

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/brand-ink-open/BrandInkOpen.tsx (originally frames 0-83 of template/src/aifl/live/SceneOpen.tsx)
