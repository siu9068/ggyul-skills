---
id: camera/terminal-3d
name: Terminal 3D
summary: Three terminal windows scattered in 3D space. The camera flies between windows with a sine pull-back in transit, and at each window a typewriter types a command and the output slides out line by line. A spatial narrative of command execution.
use: CLI/workflow demos for developer products; shoot "three commands" as a three-station spatial journey.
duration: "about 8.2s (246f@30fps; three stations of about 2-3s each + two 30f flights)"
energy: 3
tags: [camera, terminal, cli, typewriter, 3d-space]
---

> Energy: Medium (flight gives motion, typing gives rhythm, overall a steady technical narrative; ends on one ● READY highlight)

## Intent
Terminal output is by nature "flat scrolling", the opposite of film language. This card spatializes it: each command occupies a physical window in space, and the camera visits window after window as if walking through a server room. The pull-back during flight lets the viewer glimpse "there are more windows", a sense of the whole workflow.

## Motion essentials
- Each of the three windows holds a pose (x/y/z/ry, world coordinates in px), and the camera uses the **inverse transform**: `translateZ(-pull) rotateX(tilt) rotateY(view−ry) translate3d(-x,-y,-z)`. Writing the window pose table gives you the camera path. Each station keeps an 8-10° side angle (VIEW table), so on landing the window is not fully front-on: readable and with volume.
- Windows are laid out at real screen size (1180×620, command 52px / output 38px monospace), and are rasterized 1:1 when the camera lands. No outer scaling, so the text stays sharp (Q2).
- Two flights of 30f each (swift asymmetric in-out), with a pull-back bulge of `sin(π·u^0.85)×1250px` in transit. At the peak the frame shrinks to ~0.6 and all three windows share the frame ("a glimpse of the whole"). Horizontal directional blur by camera screen speed (active only during flights).
- Depth of field: each window computes focus from its distance to the current station, giving `blur 0-3px + brightness 0.62-1 + opacity 0.72-1`. When pulling back, depth of field deepens overall (defocus narrows with pull), so in the wide view all three windows are still recognizable as terminals.
- Spatial anchors: the floor is an SVG perspective grid drawn line by line with a projection formula fully isomorphic to the world (constant line width, no flicker). Behind the focused window there is a patch of backlight and under it a pool of accent-color reflection (both projected to screen from the window center). Behind each window stands a 560px outlined step number, which creates parallax with the window during flight.
- Three elements of the typewriter: the command types character by character (deterministic jitter of 0.75-1.65f per character, an extra 0.6f pause on spaces); a block cursor hugs the end of the text (solid while typing, blinking on an 8f half period once done); after typing, pause 2f, then Enter. Output is terminal-style fast printing (each line 6f snappy fade-in + slides back 10px from the left, line spacing 4f). The status slot first spins a braille spinner for ~6f, then lands as ✓.
- Typing start TYPE_AT `[8, 94, 184]` always comes after arrival: no typing during flight, so attention does not split. The film's only bloom goes to the third window's ● READY as the title (Q4).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Pull-back bulge | sin(π·u^0.85)×1250px | Without it the flight is a "pan" with no "takeoff and landing"; <800 only two windows are visible in flight, the sense of the whole is lost |
| Flight/stop | Flight 30f, ~60-90f at each station | The stop must fit typing ~20f + output ~20f + reading >=14f |
| Side angle | 8-10° (VIEW table) | 0° degrades into a flat screenshot; >18° monospace text is squashed by perspective and unreadable (Q6) |
| Depth of field | blur <=3px, ×(1−0.45) when pulling back | Too much defocus blurs the whole flight, and the spatial relationship does not read |
| Typing rhythm | 0.75-1.65f per character + spaces +0.6f | Constant-speed typing reads as a machine replay; >2.5f per character and viewers get impatient |
| Output printing | 6f snappy, line spacing 4f | Terminals "spit" output; slow slide-ins (>12f) read as PowerPoint |
| Window poses | x spacing ~1500px, z −220 to +260, ry ±14-28° | Angle differences and front/back staggering are where the "scattered in space" feel comes from; all facing forward degrades into a flat carousel |

## Known pitfalls
- The camera is an inverse transform, so **the window transform, the world transform, and the project() for floor/backlight must be isomorphic in all three places**. To change poses, only change the POSES / VIEW data; to change the camera chain, change all three together, otherwise the floor grid and windows will "slide".
- The command/output copy is an illustrative video-shotcraft production flow (shotcraft init / render / export: build storyboard, render, mix and export). When swapping in a project's real commands, keep the information structure of "short command, 3-5 lines of output".
- Cursor blinking is frame modulo (8f half period), so changing durations does not affect it; keep the contrast between "solid while typing, slow blink while idle".
- The third window's READY line pops at ~220f; leave at least ~24f of hold after it, otherwise the last frame does not settle.
- The cursor must hug the characters already typed: do not use opacity 0 placeholders for untyped characters (that pushes the cursor to the empty end of the line, floating).
- The whole-stack SpeedBlur is a full-screen SVG filter, enabled only when flight speed is >0. Still segments cost nothing; do not make it always-on.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/terminal-3d/
(Terminal3D.tsx)
