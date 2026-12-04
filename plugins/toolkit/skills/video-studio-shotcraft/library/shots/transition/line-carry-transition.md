---
id: transition/line-carry-transition
name: Line carry transition
summary: A line relay pan transition. Scene A's progress bar extends out of frame, the camera pans along with the line, and while moving the line turns corners to draw scene B's card frame, with no cut at any point.
use: Between two scenes with a graphic kinship (progress bar to card frame, underline to chart axis); the signature transition slot of a video, the graphic relay of the Catch Me If You Can title sequence.
duration: "~6.3s / 190f (progress bar fills 36f + shoots out 10f + pan 56f + frame closes 24f + in-frame poster 30f + still 24f)"
energy: 3
tags: [transition, camera, line, pan, continuity]
---

## Intent
The three big families of the transition library (travel / hidden cut / solid block) all answer "how do scenes change". This card's answer is **they don't change at all: one line leads you across**. When the progress bar fills, its end extends into a long line that shoots past the card edge. The camera follows the line and pans 1920px into a new world. While moving, the line turns right angles to draw scene B's card frame. The frame closes, content fades in, and from start to finish the viewer's eyes never leave the line. Graphic continuity is itself the transition. Difference from match-cut: that aligns shapes on both sides of a cut point, so it is still a cut; this is continuous drawing, **with no cut**. The line's identity needs narrative logic (the progress bar is "done", so it extends outward). A line with no reason is just decoration.

## Motion essentials
- A 3840-wide world container uses translateX as the camera, moving 1920px over 56-112f, smooth in-out (bezier .65,0,.35,1).
- One hand-written polyline path (progress bar 648 + shoot-out segment + right angle + 720x480 rectangle frame, total length 4944) runs dasharray evolve the whole way, with drawn length driven per segment.
- **Vital point: during the pan, drawn = 1144 + cam, so the line grows at the same speed as the camera.** The pen tip is pinned at about frame x≈1480, right of center, never leaving frame and never falling behind. Once it loses speed, the viewer loses the line, which means losing the transition.
- **Continuous velocity at handoffs**: the progress bar eases out to zero speed, then holds full for 6f (state flips to complete, a checkmark pops), the shoot-out segment has zero speed at both ends (swift), the camera starts in-out from zero speed, and the frame-closing in-out catches the camera's landing at zero speed.
- The pen tip is the only accent-color dot in the whole video (terracotta r=14 + halo). After the frame closes it dissipates at 136-142f and is conditionally unmounted (the mask-removal ruling).
- During the pan, world content (cards, dot grid, exhibit labels) gets horizontal motion blur by camera speed (SpeedBlur, <=16px), while the line and pen tip stay sharp outside the blur layer. Drafting tick marks grow under the line after it passes, giving the eye a speed reference in the middle of the pan when only the line is in frame.
- Scene B's exhibit label title sits outside the frame and can rise around the time the camera arrives. The poster inside the frame must wait until the frame closes (from 136f) to grow.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Line body | 8px solid ink line, square caps + right-angle miter | Too thin and it gets lost during the pan; dashed reads as an unfinished state |
| Pan ratio | 1920px / 56f (average 34px/f) | For a longer pan, lengthen the duration proportionally instead of speeding up; at peak speed >80px/f the pen tip starts getting lost |
| Pen tip position | Frame x≈1480 (about 77%, right of center) | Centered reads as "the line chasing the camera"; near the edge, one wobble and it leaves frame |
| Corners | Hard right angles, not rounded | Soft rounded corners lose the drafting feel, and the Saul Bass flavor is gone |
| Frame closing | In-frame content appears only from the closing frame | Content appearing before the frame closes wastes the line's suspense |
| Ending | >=24f true stillness after the poster finishes growing | The pen tip ink dot must be conditionally unmounted; any residue ruins the stillness |

## Known pitfalls
- The demo is a handmade video-shotcraft render scene (beige paper + ink + terracotta; A is a render-and-publish progress card, B is this video's poster). The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- Relationship to draw-svg-trace: that is element-level stroke call-out (the line belongs to an element); this is scene-level line relay (the line belongs to the camera). Both can coexist in one video, but the line's semantics must match: both ink 8px geometric hard lines, or both hand-drawn feel. Mixing reads as two art directions.
- At most once per video. This is a signature transition, not a routine one; the second time, the magic gives itself away.
- The starting point must be a natural extension of an existing graphic element (progress bar fills, underline finishes drawing). A line out of nowhere reads as a screensaver.
- Sound: a continuous pen scratch while the line grows, a light tap when the frame closes (sound-design §4.5).

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/line-carry-transition/
(LineCarryTransition.tsx)
