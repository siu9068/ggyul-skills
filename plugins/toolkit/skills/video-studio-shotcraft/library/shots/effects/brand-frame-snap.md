---
id: effects/brand-frame-snap
name: Brand frame snap
summary: A brand-color frame grammar where a thick solid frame grows around the full screen before the content and the screen-recording window drops inside it; on a mode switch the whole frame hard-flips color and the in-window layout changes on the same frame, so one borderColor handles chapter navigation, state indication, and brand presence.
use: The packaging layer for a whole product film with two modes or two chapters (blue = mode A, green = mode B color coding); branded wrapping for real screen-recording footage.
duration: "about 4.7s (140f) per color flip; the frame itself can stay for the whole film"
energy: 3
tags: [effects, transition, brand-frame, color-flip, mode-switch, screen-recording]
---
> Energy: medium (high at the flip moment, otherwise a quiet packaging layer)

## Intent
Real screen recordings laid full-screen have no brand presence, and a logo watermark looks cheap. This card "mounts" the recording in a thick brand-color frame. The frame **appears before the content** (hang the frame first, then the picture, for a sense of ceremony). After that, the frame color becomes the semantic code for the whole film: in the demo, cobalt blue = Design and orange-red = Dev Mode (the original was blue/green; what matters is opposing hues plus a lightness difference). On a chapter switch the whole frame hard-flips color within one frame, with no gradient. The hard color cut is the visual equivalent of a "gear shift" sound. On the same frame the in-window layout switches from A to B and the corner label and badge change text; the three changes on one frame make the "mode switch" land hard. Division of work with theme-switch-moves: that card changes the skin of the UI itself (with a sweeping boundary), this card changes the "frame" packaging layer (same frame, no boundary), and its meaning is a mode or chapter switch, not a theme switch.

## Motion essentials
- The frame is 4 solid color bands (not the border property). Thickness grows from 0 to 60px with snappy over 19f (a visible frame already exists on frame 2). The opening has 22px rounded corners (corner fill blocks), and the bands carry a thin glaze, lighter on top and darker on the bottom. The flip = changing background on a single frame, frame-deterministic.
- The product window (1560×864, laid out in native pixels) drops into the frame with spring(damping 15, stiffness 115) from 660px below, plus a forward tilt of 18° to 0 and scale 0.88 to 1 (starting at frame 10, midway through the frame's growth). The drop gets vertical motion blur by speed, and the shadow tightens from 70 to 22 with height.
- Motivation: the cursor slides in an arc toward the Design | Dev toggle in the title bar over 56-80f, presses at 80, releases at 84 = the flip frame.
- Four things happen on the flip frame: frame color change + in-window layout hard cut from A to B (right column light inspector to dark CSS panel, left column layers to tokens, blue selection box to orange annotation) + corner label text change on the frame band (DESIGN to DEV MODE; the video-shotcraft wordmark stays at top right, using the single-color white logo on the band) + toggle state.
- At the flip, overlay a 3-frame radial white flash (starting at 0.6 with stepped decay, brightest on the frame band) + a damped bounce in frame thickness (exp(-0.24t)·cos(0.95t)·12px) + a ~1% hitch in the content, for a "gear shift" impact. Aftermath: annotation lines draw in staggered by 3f, value pills pop out with overshoot.

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Frame thickness | 60px (1080p), corner label 30px bold all caps | Too thin reads as an outline and the corner label cannot fit a readable size; above 64px it starts eating the content area |
| Frame growth | 19f snappy, 10f ahead of the window | The frame must come first; if the content arrives first and the frame wraps it afterward, it reads as a patch |
| Window landing | spring(damping 15, stiffness 115), y 660 to 0 + rotateX 18° to 0 + scale 0.88 to 1 | Landing "inside the frame" is the semantic point; the landing position must be fully inside the bands |
| Flip timing | demo 84f (cursor release frame); wait a beat (≥30f after the window settles) before flipping | If it flips before the window is settled, the viewer has not yet learned "blue = current mode" |
| White flash pulse | 3f, 0.6 to 0.2 stepped, radial (brightest at the band) | Helps the eye register "this frame changed"; >4f reads as background flicker and steals focus from the flip |
| Thickness bounce | exp-decay cos, initial amplitude 12px | A pure hard cut is a bit dry; the bounce is the mechanical feedback of "the gear clicking in" |

## Known pitfalls
- The demo was tuned with a hand-built design tool window (the band's corner label is the video-shotcraft logo plus wordmark, and the canvas shows a video-shotcraft promo card). The parameters are a tuning starting point, not production-final, and must be re-verified against real footage on first real use.
- The flip must truly be on the same frame: if the frame, the in-window layout, and the corner label text are offset by even 2f, the "gear shift" falls apart into three small animations.
- Keep the color code consistent across the whole film: no green primary UI elements in blue-frame sections. Once the code is diluted, the flip is just a color change.
- The frame is a packaging layer, not the subject: at most 2 flips per film. More reads as a neon sign (P4 restraint principle).
- The two mode brand colors need enough contrast (demo cobalt blue #2F55FF / orange-red #FF5B1F, opposing hues plus lightness difference). Flipping between adjacent hues at the same lightness is the same as not flipping.
- Keep the in-window UI in neutral ink; the accent color follows only the mode (selection state is blue in blue sections, annotations are orange in orange sections). Otherwise the UI's own colors dilute the code.
- Sound: pin a crisp mechanical click or gear-shift sound on the flip frame, with the white flash on the same frame as the sound. The frame growth stage can be silent.

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/brand-frame-snap/
(BrandFrameSnap.tsx)
Original source: figma-devmode 0:28-0:32 + 0:43-0:47
