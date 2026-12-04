---
id: camera/depth-layer-moves
name: Depth layer moves
summary: Layered depth camera move. A multiplane parallax track where 3 layers at graded speeds slide sideways to create depth, and the hero lifts when the track settles.
use: 'Sections where a flat screenshot needs "thickness": horizontal tours of card sets, lists, or full pages.'
duration: "4-5.5s continuous (demo 165f)"
energy: 3
tags: [camera, parallax, multiplane, depth, horizontal-pan]
---

> Energy: Medium (texture-driven)

## Intent
A full-page pan is "looking at the page"; layered depth is "being inside the page's space". The parallax track adds depth to a sideways move (the Disney multiplane camera principle, the same texture as the Linear film).

## Motion essentials
- **Parallax track (3 layers + a 0x text layer)**: the same drive displacement is multiplied by each layer's coefficient. Background full page (0.35x, scaled up one step, blur 5px, desaturated to 0.7, plus a same-hue atmospheric haze that is denser at the top and lighter at the bottom, receding into ambience); midground real card set (0.7x, the main reading layer, no blur, two soft shadows falling on the "desk"); foreground floating blocks (1.4x, blur 7px, deep far-cast shadow, sideways smear by speed, sweeping past the lens). The demo (MultiplaneReal) uses sand warm beige: the foreground is 5 enlarged terracotta / ink label pills (taken from real labels on the cards), and a static title layer is pinned to the frame (0x: video-shotcraft logo and wordmark eyebrow, "Your page, in depth." 120px). The text stays still while the world moves, which makes the parallax easier to read.
- The track has an end: the total drive is solved backward from "card4 is exactly at screen center when the midground settles", asymmetric in-out (bezier 0.45,0,0.18,1) over 130f. After settling, the hero lifts (elevation 6 to 26, 1.035x, ~8f later than the position converges) and gets a terracotta outline and an "In focus" corner tag; the last frame is the poster. The foreground pills' world coordinates are arranged so that "only two remain pressed against the bottom edge of the frame at settle".
- Do not break up the real page layout: the whole page becomes one layer, and independent elements get their own layers via slices. The relation between layers is "depth of field", not "the page torn apart".

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Parallax layer coefficients | 0.35 / 0.7 / 1.4 (+ 0x text layer) | A gradient of >=2x is needed for layers to be distinguishable; <=4 layers to avoid overload |
| Layer anchors | Foreground/background blur + background desaturation + atmospheric haze | Without blur/saturation anchors it reads as "stickers flying around" |
| Track end | Drive solved backward to center the hero | A constant-speed sideways move with no end reads as a screensaver; after settling give the hero one beat of lift |

## Known pitfalls
- The main reading layer must be a high-res texture with no blur; the viewer is reading it.
- Real-time full-screen `filter: blur()` that changes every frame is expensive (measured render time differences of 3x or more): put the blur on small elements inside a layer, not on a layer container that fills the frame.
- Parallax combined with PageCam rot 3D (oblique parallax) is unverified; in production render a still first to confirm.
- Parameters were tuned and promoted on placeholder assets and are not production-final; re-verify after the first real use.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/depth-layer-moves/
(MultiplaneReal.tsx)
