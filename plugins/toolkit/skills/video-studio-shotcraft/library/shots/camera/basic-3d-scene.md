---
id: camera/basic-3d-scene
name: Basic 3D scene
summary: impress.js-style spatial presentation. Cards are scattered through 3D space with different positions, rotations, and scales; the camera takes the inverse of each step's pose and flies to align with each in turn, and the last step pulls out to an OVERVIEW.
use: Spatial storytelling for concepts, roadmaps, or three-step methods; replaces flat slides with "a new spatial viewpoint for every step".
duration: "about 7.5s (225f@30fps; four stations, three flights of 28/32/32f, each stop >=30f)"
energy: 3
tags: [camera, 3d-space, impress-style, overview, chapter-cards]
---

> Energy: Medium (each transition carries a spatial surprise; the stops are quiet card reading)

## Intent
Turn "next slide" into "traveling through the space of ideas": each card has a pose as well as a position (at station two the world turns 38° left, at station three the whole frame lies on its side at 90°). When the camera aligns to a card, the viewer's world turns with it. The spatial change itself becomes the ritual of "entering a new chapter".

## Motion essentials
- The core recipe in one line: **camera = stepTransform.inverse()**. Each station only writes the card's own pose (x/y/z/rx/ry/rz/s). The camera transform takes the inverse as `scale(1/s) rotateZ(-rz) rotateY(-ry) rotateX(-rx) translate3d(-x,-y,-z)`, in strictly reversed order.
- The demo uses a graphite dark field (near monochrome with champagne gold accents) and video-shotcraft's three chapter cards Frame / Craft / Ship (the brand tagline split into three chapters, with logo and wordmark hung on the right of each card header). Cards are 1240×700 with **native 1:1 layout** (when aligned they map to screen pixels with no upscaling from design coordinates, so text stays sharp): 156px title, 44px caption, and a 560px light-weight chapter number cropped by the card edge.
- Each of the four station poses has its own dramatic point: STEP01 at origin, front-on; STEP02 (1690,−260,−650) + ry−38°; STEP03 (2590,830,−850) + rz90° (the frame lies on its side and the camera rotates to straighten it); OVERVIEW s=2.7 (camera pulls back by 1/2.7). The overview station position is solved backward from "the three cards land top right, bottom left is left free for the end card".
- Chained flight interpolation: three flights at 36-64 / 96-128 / 158-190 (frames), asymmetric in-out bezier(0.62,0,0.16,1). During each flight between stations the camera pulls back an extra 30% (hop, sine envelope) so the viewer sees the other cards in the space. Flight segments get time-sampled motion blur (shutter 0.5f, 1-8 subframes adapted to camera displacement).
- Stops are not dead: after landing, the camera pushes in very slowly by 1.5% (the next takeoff reverses it on the same curve), and a gold progress line at the card bottom fills for the current segment. The title rises letter by letter from below a line starting 8f before landing; each card is revealed only once.
- Spatial reference: 70 real 3D dust particles hang in world coordinates (each with its own z), so all parallax comes from the camera. Enter/exit focus uses "station distance" `d = |af − i|` to drive `opacity 0.22-1 + blur 0-7px`; in the overview segment all cards return to 0.85.
- The OVERVIEW end card hangs on the overview station pose (laid out at 2.7x, and the camera looking back at 1/2.7 gives 1:1 on screen). The eyebrow is the video-shotcraft logo and wordmark; "Craft the shot." rises word by word in a 150px serif; the tail hold pushes in 1.5%.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Station pose | At least one new transform dimension per station | Moving only x/y is a sliding slideshow; the rz station (frame rotation) is the memorable beat, use it once per film |
| Flight duration | 28-32f | Segments with rotation should not be shorter than 28f; viewers need time to understand "the world is turning" |
| Stop duration | >=30f | Card reading time; when a card has a lot of text, add stop time rather than cutting flight time |
| Hop pull-back | 30% | 0 = panning flush against the card face, no sense of space; >50% makes every segment look like an overview |
| OVERVIEW scale | s=2.7 | Larger values make the overview feel "higher up"; fix the overview poster composition first, then solve each station's world coordinates backward |
| Focus falloff | opacity floor 0.22 + blur peak 7px | Do not take the floor below 0.2; out-of-focus cards must stay "present", pure black loses the sense of space |
| perspective | 2600px | About 3:1 against the max |z| (850); deeper z needs a matching increase in perspective to avoid distortion |

## Known pitfalls
- The rotation order of the inverse transform (Z, Y, X, reversing the forward X, Y, Z) must not be shuffled. A wrong order is invisible on single-axis rotation but tilts multi-axis compound stations.
- The card pose is consumed in two places: the card's own transform and the camera formula. To add stations, only change the POSES table; leave both transform strings alone.
- On the rz90° station the card text lies on its side too and only becomes readable after the camera straightens it. This is by design (the "oh, now I get it" moment of straightening), but keep that station's copy short.
- When the end card hangs in the world, it is skewed during the last flight. Reveal it late (fade in after the flight is half done) and start the letter-by-letter reveal only 6f before landing.
- There is no return trip after OVERVIEW; use it as a section closer. To loop back to STEP01, add a fly-back segment at the end (cam lerps back to POSES[0]).

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/basic-3d-scene/
(Basic3DScene.tsx)
