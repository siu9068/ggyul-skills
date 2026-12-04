---
id: opening/crane-rise-reveal
name: Crane rise reveal
summary: Open tight on one row of data, then the camera rises and pulls back along Y with deceleration while rows stream in until the whole dashboard fills the frame.
use: A "from detail to whole" establishing opener; the reverse of drone-dive-landing (whole to single point).
duration: "5.5s (165f: close-up hold 24f + rise 102f + settle/aftermath/still 39f)"
energy: 4
tags: [camera, data]
---

## Intent
The opening establishing library already has drone-dive-landing: it slams from a god's-eye view into a hero close-up, "whole to focus".
This card is its mirror, "focus to whole". First hold tight on one real row of data so the viewer sees "what this is", then pull back and up like a crane while row after row streams into frame, until the whole product fills the screen: "the row you just saw is only one cell of this wall".
It suits openers that sell product scale or content richness. Use only one of the two directions in the same film.

## Motion essentials
- transform-origin is fixed at top-left, with the linked formula `translate = screen center - aim point x scale`.
  The aim point moves from (left part of the tracked row) to (page center), and scale goes 3.0 to 1.0. Both **share one progress value on the same asymmetric easing bezier(0.2,0,0.25,1)**: one p = one camera making one move (same ruling as style C).
- The decelerating curve (fast then slow) is what makes it feel like a crane: a strong start and a gentle stop at the top. It starts from zero velocity and peaks at 19% (about 2.3x the average speed), so it never jumps from the hold straight to top speed. During the hold the camera first "takes a breath" and pushes in 1.5% as an anticipation.
- Focus: during the close-up hold only the tracked row is solid (cobalt background + a breathing tracking dot at the row start). All other rows are pushed down to 38% and return to full about 26f after liftoff. Let the viewer read "this one shot" first, then everything.
- Row-by-row light wash: when the top edge of the camera's visible area `visTop = fy - 540/s` first crosses a row's top edge, an accent-color wash sweeps that row from start to end (rises over 3f, falls over 18f after 6f, with a 1px accent stroke). This is where the readability of "streaming in" comes from. The trigger frame is solved frame by frame and stays strictly in sync with the camera move.
- Sense of scale: the header KPI (frames rendered today) counts from 0 to 48,210 during the rise (expo-out, finishing on the same frame as the camera move). The window shadow grows from close contact to floating height as the camera pulls out, and the stage dot grid drifts at 0.35 parallax. In the end the window reads as a physical object on a stage.
- Aftermath: after the settle, the tracked row's status pill flips from "Rendering" to "Rendered" (spring damping 16 + checkmark draw + progress bar fills up). It is the only small event during the hold.
- On a white background "brightening" is invisible. **Darkening or adding color is what reads** (ruling: a brightness lift on a white card does nothing).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Starting close-up | scale 3.0, aimed at the left part of the tracked row (shot number / transition in 63px large type; the bottom edge of the framing stays above the window's bottom edge, nothing outside the window shows) | Hold >=20f so "this is a row of data" is readable before takeoff |
| Rise | 102f bezier(0.2,0,0.25,1), scale 3.0 to 1.0 | Faster than 80f and the row wash cannot keep up; slower than 130f and the middle drags |
| Focus | Non-tracked rows 38% to 100%, 26f after liftoff | Without dimming, every row has equal weight in the close-up and the viewer does not know which row to look at |
| Row wash | Triggered on line crossing, accent sweeps from row start + thin stroke, ~24f | A wash that lags the camera (fixed-interval triggering) gives the trick away immediately |
| Ending | No extra push once the frame is full; the status flip keeps the hold alive, still >=30f | R1; the full-frame frame is the standard composition |

## Known pitfalls
- The demo was tuned on a hand-built product window with made-up data (the video-shotcraft render queue). The parameters are a tuning starting point, not a production-final setting. Verify against real footage on first real use.
- The starting close-up means one row of content is magnified 3.2x and stared at. Run real footage through the high-resolution rasterization technique in aesthetic guideline Q2 first; a low-res screenshot is blurry from the first frame.
- The fast part of the rise can be wrapped in CameraMotionBlur (parameters in the motion blur row of deck-deal-flyin), but wrap only the fast first half. Wrapping the slow approach to the top softens the text (round #8 ruling). Do not put the semi-transparent wash overlay inside CameraMotionBlur (multi-sample stacking creates vertical stripe artifacts); put it on its own layer with the same camera.
- Do not use it together with drone-dive-landing in the same film (one rises, one falls, they mirror each other and the viewer reads them as the same trick). tilt-reveal, the move closest to a crane in meaning, is not in the library; do not call them by the same name.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/crane-rise-reveal/
(CraneRiseReveal.tsx)
