---
id: opening/text-as-mask
name: Text as mask
summary: Text video mask. An extra-heavy title is cut out of a porcelain-white stage, a slowly panning dark live product panel shows through the letters, and at the end, after an inhale, the letterforms rush in with exponential scaling up to 46x, overflow, and the picture inside takes over the full screen.
use: An opener or chapter card that combines a brand word or slogan with product footage; the word is the door and the product is behind it.
duration: "165f (entry 18f + drift inside the text 78f + inhale 8f + rush-in takeover 24f + settle/hold 37f)"
energy: 4
tags: [typography]
---

## Intent
Title and product footage fighting for the screen is an old problem: text first, then picture, is slow; text over the picture is cramped. This move makes them one body. The letterforms are the mask, the product only shows through the strokes, and the viewer reads the word and the footage's texture at the same time. At the end the letterforms swell and overflow the frame, and the product naturally takes over the full screen. "Walking from the brand word into the product" is told in one shot, which doubles as a chapter transition. It is in the same family as transition-travel A (letter counter fly-through): there the camera dives into the counter of a letter; here the letterform itself swells open. In the former the camera moves, in the latter the door moves.

## Motion essentials
- A bright stage (porcelain cool white + key light + vignette) + an SVG of white text on black as a data-URI handed to CSS `mask-image`; the mask layer wraps the product footage.
  Under the letterforms sits a blurred drop shadow of the same letterforms with a hue (also a data-URI image), so the letters look like windows "dug" into the stage.
- The content in the window needs large blocks of saturated color and bright lines. The demo is a video-shotcraft dark render dashboard (a cobalt-to-cyan streaming area chart flowing continuously left, a rendered-frame counter, a breathing render-queue bar chart; the kicker is the video-shotcraft wordmark, subtitle "From one prompt to a finished launch film.").
  During the drift the panel moves up 110px so the bright line passes right through the waistline of the letters and the area gradient fills the lower half of the letters. A white card or light UI showing through white-on-white letters reads as ordinary text.
- Entry: the mask wipes up from the baseline (clip-path bottom edge retracting, 16f) + settles 1.04 to 1; the kicker's letterspacing tightens and the subtitle rises.
- Drift inside the text: the product layer at scale 1.32 + translateX +150 to -150 (f18-96, bezier(0.3,0,0.7,1), gentle at both ends). The letterforms stay still and the content flows; the illusion of "a world outside the window" is the technique itself.
- Inhale: f96-104 the text goes 1 to 0.965 (swift), and kicker and subtitle exit ease-in. The anticipation before the big move.
- Rush-in 24f (f104-128): mask wrapper `scale(0.965 to 46)`, interpolated in log space by t^1.8 (`S = s0·(46/s0)^(t^1.8)`; the per-frame scale ratio keeps growing = faster and faster).
  **transform-origin must be pinned inside a solid stroke** (the demo uses the midline of the L's vertical stroke, 1236,546). Pinned inside a counter, the enlargement shows the background color.
  During the rush-in the wrapper also translates by `(960-Ox, 540-Oy)·t` to pull the vertical stroke back to the frame centerline (otherwise a vertical stroke right of center only covers the left edge at 30x).
- Inverse compensation on the content layer: wrap it in `scale(1/S) translate(-d)` (same origin) to cancel the wrapper's scale and translation, so the product footage does not distort with the mask geometry. The panel also goes 1.32 to 1 and the drift returns to zero (expo-out, f104-132, converging 4f later than the rush-in = follow-through).
- Takeover insurance: stack another unmasked full-screen layer that shares the same translate/scale transform, and fade it in only after the vertical stroke already fills the screen (t^1.8 ∈ [0.86, 0.95], S≈24x). Fading it in earlier lays a semi-transparent gray veil over the bright background.
- Ending: f132-165 the full-screen panel holds while the streaming chart keeps flowing slowly (the product is alive, not a dead frame).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Font size / weight | 470px / 900 (system-ui Black, letterspacing -22) | The strokes are the viewport; a thin weight means squeezing the product through a door crack. Text width takes ~72% of the frame |
| Drift speed | ~3.8px/f (300px/78f) | Faster and the picture inside the text cannot be read; drift along the axis with the densest information |
| Inhale | 8f, 1 to 0.965 | A rush-in with no inhale reads as "suddenly swelling"; >0.94 reads as the text shrinking to exit |
| Scale factor | 46x (matched to vertical stroke width / frame ratio: an 88px vertical stroke needs >=24x to fill) | Too little and the takeover frame still shows ghost edges of the letters |
| Rush-in curve | Log space t^1.8, 24f | Linear in log = constant-speed rush; exponent >2.5 barely moves in the first half, then swells hard in the last 3f |
| Ending | Hold >=30f after takeover | R1; at the frame the takeover completes, the product should sit in the standard composition |

## Known pitfalls
- The demo uses a video-shotcraft render dashboard designed for the shot (Render throughput, with the brand logo in the sidebar). When swapping in real screenshots, first check that large color blocks and bright lines show through the strokes. Darken light pages first or switch to a dark theme, or the letters do not read as "windows".
- Do not give the letterforms an outline highlight. Glyphs of variable fonts like system-ui are built from overlapping contours, and an outline draws internal contour lines such as A's crossbar and apex.
- The product footage inside the letters is watched in close-up the whole time. Run real footage through the high-resolution rasterization technique in aesthetic guideline Q2 first; a low-res screenshot smears into mush inside the strokes.
- After changing the word or font, the hand-tuned origin values always break. After rendering, check the direction of enlargement; if the hole is not centered, fine-tune the origin (same as the counter-center drift pitfall in transition-travel A, letter counter fly-through).
- Do not use it in the same film as transition-travel A (letter counter fly-through). Both are "a world grows out of the letters", and viewers read it as the same trick used twice (P4).
- The transforms of the mask layer and the content layer must be driven separately (wrapper scales up / content compensates inversely). Combined in one layer, the product swells with the letterforms into a 26x ruined shot.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/text-as-mask/
(TextAsMask.tsx)
