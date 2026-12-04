---
id: typography/brace-expand
name: "Brace Expand"
summary: "A pair of small curly braces touching at center springs apart left and right with one overshoot while scaling to title size; the text clip width is bound strictly to the braces' inner edges, revealing from the middle like a curtain being pulled open, then letter-spacing relaxes slightly after landing."
use: "Title cards for developer or technical products; chapter openers; a minimal beat where one symbol does the whole reveal."
duration: "about 4s (120f@30fps: cursor 0-6f, small braces hard cut at 6f, spring open at 14f, letter-spacing relax 40-64f, subtitle, hold)"
energy: 3
tags: [title, braces, clip-reveal, spring, developer, code]
---

> Energy: the single overshoot is the only peak; everything else is still.

## Intent
Among title reveal techniques this card is the most economical: no mask bars, no per-character, no displacement. It
only moves a pair of braces outward and the text gets "bracketed out". It carries a code feel by nature (`{}` are curly braces),
so in a technical product context it reads as "this is the content itself". The critical point is that the clip width **must be strictly
bound to the brace positions**: once the text fades in or wipes in on its own, the braces degrade into decoration and the curtain feel is gone.

## Motion essentials
- At frame 0 the center holds a blinking text cursor (editor feel, not an empty frame); at 6f it is **hard cut and replaced** by a pair of 0.4x "{}" with inner edges touching
  (no fade), held for 8f. First establish "this is a pair of braces"
- Spring open `ex = springAt(f, 14, { damping: 14, stiffness: 130 })`: arrives ~8f after launch, overshoot peak ≈9% at ~11f, converges at ~24f, one visible rebound
- Scale in sync `sc = mix(0.4, 1, ex)`; curtain half-width `x = (HALF − INNER)·ex·sc`, brace centers at `±(x + INNER·sc)`
  (HALF=676, INNER=64). **Displacement and scale are multiplied together**, so scaling itself also pushes the braces apart; at ex=0 the two braces' inner edges touch exactly
- Text reveal width `clip.width = 2x` (strictly bound to the braces' inner edges), 14px feather on both sides (the feather shrinks with a narrow clip)
- Text uses `scale(sc)` in sync, sharing the same sc with the braces; after landing letter-spacing relaxes from −0.05em to −0.03em (40-64f smooth), "a breath out"
- Look (midnight): monospace 300px electric-blue braces + glow (glow peak follows the overshoot, falls back over 34-64f); during the fast part of the opening, directional
  motion blur by horizontal speed (amount 0.22, capped at 16, 0 once landed); title (in the demo the brand name video-shotcraft, all lowercase) 164px weight 800 white to cool-blue gradient; background editor dot grid (32px, radial fade) +
  top light + horizon light band, and a cool light reflection under the braces that widens as they open
- Aftermath: kicker `// shot recipes for your agent` (monospace 32px cyan) enters from 44f with letter-spacing closing in, subtitle (brand line Frame motion. Craft the shot.) blurs in word by word from 54f; 70-120f the whole frame pushes in slowly 1 to 1.012
- Everything is absolutely positioned (braces, clip box and text all compute left from a 960 centerline), **no flex**: widths change the whole time and flex would reflow

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Brace appearance | hard cut replacing the cursor at 6f | The hard cut is right (the symbol is just "there"); a fade loses the few frames of "see the braces clearly first" and the opening feels abrupt |
| Spring open | spring from 14f, damping 14 / stiffness 130 (≈9% overshoot) | The overshoot is the only peak in the shot; damping ≥18 reads as sliding open with no "push"; <12 rebounds twice and reads as jelly |
| Half distance | HALF = 676px (brace center), INNER = 64px (brace center to inner edge) | Sets how wide a title fits: inner cavity = 2·(HALF−INNER) = 1224px |
| Scale | `mix(0.4, 1, ex)`, braces 300px / text 164px | 0.4 start is a "small font size" amount; start >0.8 the scaling is not visible, <0.3 the braces start out tiny like punctuation |
| Copy width | "video-shotcraft" at 164px measures ≈1130px once landed (1224px cavity minus feather on both sides) | Text much narrower than the cavity is fully exposed before the braces arrive, weakening the curtain feel; wider than the cavity gets both ends clipped |
| Letter-spacing relax | −0.05 to −0.03em, 40-64f smooth | This is the "breath after landing"; relaxing makes the text wider, so keep it inside the cavity |
| Motion blur | SpeedBlur amount 0.22 / max 16 | At amount 0.35 the peak frame smears the braces into three horizontal lines that no longer read as braces |

## Known pitfalls
- **Copy length must match HALF**: clip only crops, it does not scale. With a long title the braces cut off both ends of the text,
  so increase HALF (or reduce font size) to match; Chinese title glyphs are about twice the width of English, and 6 Chinese characters is close to the limit
- The clip width grows from 0, so text **always reveals from the middle outward**: the copy's
  visual center of gravity should be at the center (a centered single-line short phrase is best); asymmetric long and short phrases reveal awkwardly
- Braces and text must share the same `sc`: writing two separate scale curves (even with the same values)
  creates misalignment during the overshoot frames, with the braces already in place and the text still growing
- Only one overshoot: no other motion in the shot overshoots, which concentrates attention on the "push open"
  action; stacking any other back or spring overshoot devalues it
- The clip box height is hard-coded at 220px (164px title with margin above and below); if the font size changes a lot, update it too, or the top and bottom get cut
- Sound: the opening deserves one short mechanical or wooden open/close sound, silent after landing;
  for scoring discipline see sound-design.md

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/brace-expand/
(BraceExpand.tsx)
