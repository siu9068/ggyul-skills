---
id: typography/marker-underline-title
name: "Marker Underline Title"
summary: "After a large title lands, a marker underline is drawn quickly left to right under a keyword, with a variable-width stroke, rough edges and a slight upward slant that follows the italic, sitting tight to the bottom of the letters."
use: "Emphasizing a single keyword in a title (new/free/AI…); hand-drawn or human brand tone; annotation-style emphasis in body text."
duration: "stroke starts 4~8f after the title lands, the line draws in 8-12f, 1-1.5s total"
energy: 1
tags: [title, underline, marker, hand-drawn, emphasis, keyword]
---

> Energy: one stroke as the finishing touch, it does not steal the title's scene.

## Intent
A hand-drawn marker stroke appearing suddenly in a printed title uses material contrast to pull one word out of
the typesetting, like someone circling the key point on a poster with a pen. Three critical points: **fast**
(8-12f in one stroke, slower reads as a loading bar), **close** (tight to the bottom of the letters; farther away it
reads as a divider, not emphasis), **follow the letter slant** (the line under an italic word must rise slightly from low left to high right.
Slanting it the wrong way is the easiest mistake to make and looks fake at a glance; see the ruling in Known pitfalls).

## Motion essentials
- SVG path draw (strokeDashoffset or a clip window), left to right in 8-12f,
  ease-out with a slight finish (fast start, slightly slower end = hand pressure)
- Stroke shape: path varies in width (widest in the middle), rough edges (light noise perturbation or a rough brush
  texture), slightly thinner at both ends = pen down and pen up
- Position: tight to the bottom of the letters (bottom offset ≈ -0.1em), center axis slanted slightly upward to follow the italic
- Timing: the stroke starts 4~8f after the title has fully landed. The underline is "emphasis after reading the title";
  moving together with the title steals the scene
- Look (demo): the stroke goes through a deterministic dry-brush filter: low-frequency feTurbulence displacement (1.8px) for rough edges,
  and a thresholded high-frequency noise stretched along the stroke direction for fine dry-brush gaps; warm near-black ink multiplied into the paper
- The demo exports `MARKER_UNDERLINE_TITLE_DURATION = 75`: title in two lines lands offset by 22f, then underline f32-42, then still for 33f

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Underline duration | 10f (rhythm measured from the original footage; a 14f version was rejected as slow) | >14f reads as a progress bar; <6f the stroke direction is not visible |
| Distance to letter bottom | ≈-0.1em (only tight to the letter slant after tightening from -40 to -20@1080p) | Far away reads as a divider; touching the descenders gets messy |
| Slant | low left to high right, slight upward slant (follows the italic) | **Drawn the wrong way (high left, low right) looks fake at a glance**; a rework ruling |
| Stroke width | ~0.12em in the middle, ~0.6x at both ends | Even width reads as a machine line; a difference >2x reads as calligraphy |
| Roughness | light edge noise | Too rough reads as a glitch; fully smooth reads as a CSS border |

## Known pitfalls
- The demo was tuned on grayscale or placeholder material. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- Overlaps in domain with draw-svg-trace (kept as two cards on purpose): that card is general
  SVG drawing (icons, illustrations, any line art); this card is specifically the marker
  look for **text emphasis** (variable width + roughness + following the letter slant). For drawing graphics use that card
- Slant ruling: v1 with high left, low right was caught at the comparison stage. The underline slant must follow the letter slant;
  for upright text keep it horizontal with a slight wobble
- Remaining gap: the dry-brush grain at the pen tip in the original footage (notion-ai) is finer; in production you can add
  finer brush noise

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/marker-underline-title/
(MarkerUnderlineTitle.tsx)
Original footage source: notion-ai.mp4
