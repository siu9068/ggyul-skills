---
id: transition/white-flash-logo-simplify-cut
name: White flash logo simplify cut
summary: A colorful liquid-metal wordmark sits still with flowing light, builds up, then a white flash overexposure bursts from the center of the type; as the exposure falls back, a flat version of the wordmark is already in the same place. One white flash steps the look down from rich texture to flat.
use: Closing a brand section (lavish performance to a clean final lockup); the transition beat where the mood switches from showing off to a formal announcement.
duration: "about 4s (120f@30fps; performance 0-34f, build-up 34-46f, white burst 44-54f, exposure fall-back 54-76f, lock 72-96f, hold until 120f)"
energy: 4
tags: [transition, logo, white-flash, wordmark, brand]
---

## Intent
First give it full glamour (iridescent liquid metal flowing across the letter faces, one diagonal highlight sweep), then use one white flash to "purify" it into a flat single-color wordmark. What viewers read is "the show is over, this is its official look". Stepping down is rhetoric: switching from sensory texture to rational recognition. Both versions are the same size in the same position, so it reads as "the same wordmark got purified", not as swapping in a different image.

## Motion essentials
- Liquid layer (the demo word is the video-shotcraft wordmark "video-shotcraft", wordmark font 190px weight 700, all lowercase, center y=500): one span stacks four background layers, all with `background-clip:text`. (1) Iridescent base `background-size:300%` slowly flowing 1.1% per frame. (2) Vertical volume (light top, dark bottom). (3) Chrome reflection band at the letters' waist. (4) Diagonal highlight sweeping once over 6-34f (Q4: only once, only for the hero, clipped into the glyphs). Same-color bloom under the type (blur 38px) + flipped floor reflection (0.22, fading mask). The whole frame pushes slowly 1 to 1.035 over 0-44f.
- Build-up 34-46f (EASE.exit, faster and faster): wordmark brightness 1 to 1.7, bloom stronger; a horizontal anamorphic flare stretches out from the center of the type (wide soft halo + 4px thin bright core, core fading at both ends).
- White burst 44-50f: a radial white mass grows from the center of the type to fill the whole screen (radius 80 to 1580px, quadratic ease-in, visibly swallowing the wordmark in the last 3 frames); 50-54f pure white hold (breathing room), with the scene change happening at 50f while fully white.
- Exposure fall-back 54-76f: white layer 1 to 0 (quint-out, fast then slow, like eyes adjusting to bright light). The flat wordmark underneath has long been in place and only does a 1.03 to 1 focus settle.
- Lock: an amber 96px short line draws out from the middle over 72-86f, the lens-engraved logo above the wordmark draws over 74-96f (viewfinder frame revealed first, then the amber diagonal slides in), the brand short line "Frame motion. Craft the shot." rises word by word (from 78f); 96-120f very slow push-in 1 to 1.01.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| White burst window | 44-50f radial fill (t² ease-in) + 50-54f pure white | The burst must "accelerate in"; an even full-screen fade-in reads as an editing soft cut, while bursting out of the center of the type reads as "the type glowing into overexposure" |
| Build-up | 34-46f, brightness x1.7 + horizontal flare | Cut the build-up and the white flash has no warning, like a dropped frame; adding box-shadow to the flare core brings a dark ring (tested) |
| Exposure fall-back | 54-76f, white layer recedes with quint-out | Replacing the fall-back with a flat wordmark fade-in creates a second action, "a word floating up on white"; the fall-back makes the wordmark "always have been there" |
| Flat entry | 1.03 to 1 (snappy, 52-78f) | >1.06 reads as the wordmark popping out; also fading in stacks with the fall-back into two reveals |
| Wordmark size | Liquid / flat both 190px, same center (size set by frame width for a 15-character wordmark; a 4-letter short word can go to 300px) | If the two versions differ in position or size, it reads as a new skin on a different subject |
| Brand constants | `PAPER` / `FLAT_INK` / `FLAT_ACCENT` (defined at the top of the block; the demo already maps them to video-shotcraft's edit paper / set ink / lens amber) | Swap in the project's brand colors to adopt it; usually keep the liquid layer's iridescence (it is the "performance", not the brand); the logo appears only in the flat section, never with liquid texture (brand guidelines forbid gradients/glow) |

## Known pitfalls
- The scene change happens on the fully white frame at 50f (render either the dark scene or the paper, not both); the white layer must not recede before 50f, otherwise both scenes are visible at once.
- `WORD` = `BRAND.name` (15 characters); changing the word requires adjusting the font size `FS` in sync. The liquid layer / bloom / reflection / flat layer all share `wordStyle` and `wordText`.
- With +0.03em letter spacing on the wordmark, the two crossbars of "ft" meet exactly, and at large sizes the seam shows an anti-aliased bright line. The demo sets the spacing after f to zero so the two strokes overlap.
- An SFX on the white burst is mandatory (impact/whoosh-bright type); a silent white flash reads as dropped frames in the footage.
- The highlight must be clipped into the glyphs (background-clip:text). A radial light spot laid over the type spills outside the glyphs and smears into white fog on a black background (Q4 light spill).
- The background in the second half is bright paper. If the next shot is a dark scene, add another transition, or reuse this card's ending with a straight cut.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/white-flash-logo-simplify-cut/
(WhiteFlashLogoSimplifyCut.tsx)
