---
id: rhythm/quad-split-parallel-scenes
name: "Quad split parallel scenes"
summary: "The frame hard-cuts into a 2x2 grid; the four quadrants run their own micro-scenes in parallel (typing, snap push, word by word, interaction chain), with key beats offset by 3-6 frames to create an information barrage."
use: "Montage beats in rhythm sections where \"many features happen at once\"; the density peak in the middle of a trailer."
duration: "90f (3s@30fps: 0-62f parallel barrage + 28f end-state hold, no transitions throughout)"
energy: 5
tags: [split-screen, grid, montage, parallel, rhythm, offset-beats]
---

## Intent
Replace sequential showing with parallel density: four things happen in front of the viewer at once. The viewer cannot read each one in detail, but every 3-6 frames some quadrant "moves", so the scanning rhythm stays pinned. This is a technique card: all panel content is replaceable, and the offset-beat choreography is the recipe.

## Motion essentials
- Four independent quadrant scenes (content is an example: four things happening at once while video-shotcraft makes a promo film). TL: browser tabs overshoot-pop in one by one + address bar types character by character + at 44f the page loads and a large headline slides up from below + inQuad slow push 1 to 1.1 throughout. TR: terminal command types + two lines of output + as the last line appears, a whip snap push 1 to 1.85 (sin envelope, blur 5px, old lines drop to 8%). BL: three 132px big words overshoot-drop and slam in one by one. BR: approval card slides in, cursor flies on a bezier to Approve and clicks, button turns Approved, second flight to Publish and click, live notification pops up and counts.
- **Offset beats are the soul**: TL tabs 6/11/16/21, page 44; TR output 27/33, snap push 37; BL words 14/30/49; BR click 25, color change 27, click 52, notification 56. Any two adjacent heavy events are >=3 frames apart. Something is always moving, but things never move together.
- The two typing cursors blink with offset periods (16 frames vs 14 frames +5 phase) to avoid blinking together.
- The four panels alternate lightness in a checkerboard (ember: cream #f7eee4 / warm black #160d09 / solid orange / latte #e9d7c4), split by 8px warm-black gutters + 20px rounded corners. Text in panels is re-laid out for 1080p (secondary >=32px, main words 132px).
- After 62f all four panels stop at their end state (Launch film. / promo.mp4 ready / Prompt. Render. Ship. / Live · 3,214 views), forming one complete poster that holds 28f.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| beat offset | 3-6 frames between adjacent heavy events | <2 frames reads as the same beat (moving together = stiff); >8 frames the density scatters and the barrage feel disappears |
| TL slow push | inQuad 1 to 1.1, origin 50% 90% | A slowly accelerating "noise-floor motion" throughout so even a still panel is not still; too large and the window hits the corner label |
| TR snap push | 37-47f, scale 1.85 + blur peak 5px, old lines fade to 8% | This is the heaviest beat in the card, put it on a BGM accent; the blur envelope must be sin (symmetric in and out) |
| typing speed | TL 20 characters / 0-40f, TR 19 characters / 0-24f | When changing copy, keep the character count close, or the typing rhythm drifts relative to the other quadrants' offsets |
| BR interaction chain | slide in 4, travel 14, click 25, color change 27, second travel 38, click 52, notification 56 | Each step links to the next; changing any step means shifting everything after it; the overshoot pop of the notification is the accent at the end of the chain |
| background | light / dark / accent / light checkerboard | When swapping in a project theme color, keep the lightness difference between adjacent panels >=15%, or the grid-line feel disappears |
| close | end-state hold 28f after 62f | After the parallel barrage you must give one beat for all four panels to be read at once |

## Known pitfalls
- This is a technique card: the content of all four panels can be swapped wholesale (product screenshots / screen recordings / other motion cards), but **the offset-beat table must be rearranged**. New content's keyframes inherit the original timetable, or the four panels become a collage of four independent videos.
- The barrage section of about 2.1s is the density ceiling. To make it longer, give each quadrant a second round of events, or the second half has "nothing moving". The closing hold is counted separately.
- Cursor blink is computed from the frame number (period 16f / 14f+5). After changing the timetable, recheck the phase offset between the two cursors.
- All four panels typing at once / popping in at once is the most common degraded version. How to check: step through frame by frame; no frame should have heavy events in two quadrants at the same time.

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/quad-split-parallel-scenes/
(QuadSplitParallelScenes.tsx)
