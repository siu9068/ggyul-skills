---
id: camera/cursor-flyover
name: Cursor flyover
summary: After a full-page overhead view, the camera flies to four feature areas in turn for zoomed-in close-ups; an SVG cursor arrives first to point, its click leaves a ripple and triggers a UI response, and the camera finally pulls back to the overhead view.
use: Feature tour of a single-page product; one shot takes the viewer through four feature areas with the cursor as the "tour guide's finger".
duration: "about 8.0s (240f@30fps; overhead 22f, four stations of 44f each (20f flight + 24f stop), pull-back 24f, hold 18f)"
energy: 3
tags: [camera, cursor, feature-tour, zoom, click-ripple]
---

> Energy: Medium (evenly spaced cruising; rhythm comes from the click ripples)

## Intent
A shot-saving replacement for "four features in four cuts": one continuous camera strings the four corners into a single tour route. The cursor is the viewer's attention proxy: wherever it goes and clicks, the viewer looks. Because the space is continuous, the positions of the features relative to each other are remembered along the way.

## Motion essentials
- The demo uses a porcelain light field (cool white with cobalt blue): the video-shotcraft workbench overview (logo and wordmark in the top bar) is laid out 1:1 native on a 2400×1500 world canvas. Overhead s=0.66 shows the whole; close-up s=1.3 (32px world text becomes 42px on screen, readable).
- The camera steps through a lookup table: CAMS[0] overhead, then the four module centers (top left Frames rendered, top right Shot previews, bottom right Release flags, bottom left Top shots). The three channels `x/y/s` interpolate with an asymmetric in-out (bezier 0.55,0,0.18,1: decisive start, very soft landing). During each flight between stations, s pulls back an extra ~8% and pushes back in (hop), with directional motion blur by screen speed (SpeedBlur amount 0.09, capped at 8px).
- Transform formula `translate(960 − x·s, 540 − y·s) scale(s)`. x/y is the camera's aim point (world px); edit the table to change the tour route.
- **The cursor is the hand, the camera is the eye**: the cursor moves first (swift 16f, a light arc perpendicular to the displacement, arc zero at start and end); the camera starts 2f later and settles in 20f. The cursor "aims" for one beat on the target, then presses (clickAt = start +22f): it shrinks to 0.84 over 3f on press, then overshoots and springs back. The cursor is drawn in screen space and is always 40px on screen.
- Each of the four landing points aims at a real control, and every click gets a UI response: segmented control 30D to 90D (thumb slides, the big number's old value slides up while the new value rises from below, and 12 bars spring to new heights with staggered timing) / data point tooltip pops in with overshoot and a leader line drops / toggle slides on a spring and a grayscale progress bar goes 0 to 25% / table row tints, an accent bar appears, and a checkmark strokes in.
- Each click triggers an 80px ring ripple (18f, scale 0.3 to 1.5 fading out).
- After station 4 the camera pulls back to overhead with smooth 24f, so all four states share the frame (the "tour is over" group photo); the tail pushes in very slowly by 1%.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Close-up scale | s=1.3 (overhead 0.66) | World is natively laid out; solve the scale backward from "text to be read is >=40px tall on screen"; above 1.6 modules leave the frame |
| Step rhythm | Flight 20f / stop 24f | The stop is for reading the feature; under 15f it becomes "swept past" instead of "visited" |
| Cursor lead | Starts 2f earlier, arrives 6f earlier | 0 = cursor dragged along by the camera (looks like a screen recording); >10f and viewers look at the cursor first, then hunt for the picture |
| Click ripple | 18f, scale 0.3 to 1.5 | The ripple is the metronome; four clicks evenly spaced (every 44f), pair with four SFX clicks |
| Tour order | Top left, top right, bottom right, bottom left | Edit the CAMS / TARGETS tables to change the route; keep adjacent modules visited consecutively, diagonal jumps cause dizziness |
| Closing pull-back | smooth 24f back to overhead | Without the pull-back you stop on the last module; pulling back puts all four states in one frame as a poster |

## Known pitfalls
- With real product screenshots, re-mark the TARGETS landing points at the centers of the controls in the screenshot. Screenshots must have native resolution of at least 1.3x the close-up scale (Q2).
- The camera table x/y values are world px coordinates. If the world canvas aspect ratio changes (for example switching to vertical), re-mark the whole table.
- Cursor and camera are decoupled (each has its own table), but their start/arrival frame offsets must be changed as a pair. Otherwise the camera is still moving at the click, and motion blur eats the UI response.
- Do not overdo motion blur: on a light-field UI, when the end of a hop is still at high speed, amount > 0.12 reads as "out of focus" rather than "motion".

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/cursor-flyover/
(CursorFlyover.tsx)
