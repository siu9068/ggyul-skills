---
id: interaction/canvas-materialize-moves
name: Canvas materialize moves
summary: Two forms of content "materializing onto the canvas". A, panel-to-canvas row-to-card (panel table rows fly out along arcs and morph across containers into canvas cards). B, diagram-cascade tree build (after a prompt is typed, nodes pop out layer by layer, with connectors growing before their nodes).
use: Narrative segments where an AI or collaboration tool "drops generated results onto the canvas". Form A tells "existing content changed its form of existence"; form B tells "a structure grows from one sentence".
duration: "A ~5s (150f) / B ~6s (180f)"
energy: 3
tags: [interaction, ui-entrance, canvas, ai-generation, morph, cascade]
---

> Energy: Medium

## Intent
The library's generation narratives only cover "written out letter by letter inside a window"
(document-typewriter-reveal, the document writes itself) and "the chart comes alive by itself"
(chart-live-moves). There is no vocabulary for **content leaving its container and materializing
as a new entity on an open canvas**. This card fills that gap: the canvas is the stage, the generated
items are the actors taking the stage. The crux of form A is cross-container form migration: the same
piece of content goes from "row" to "card", with position/width/height/corner radius/content layout
interpolated in sync on one spring, so the viewer reads "it flew over and transformed" rather than
"one was deleted and one was added". The crux of form B is cascade timing: lines pull nodes out, layers
feed layers, and the sense of structure comes from sequence, not simultaneity.

## Choosing between the two forms
| Form | How | Use |
|----|------|------|
| A panel-to-canvas row-to-card | Cursor clicks checkboxes one by one to tick them, then presses a button; the three rows first lift, then fly out staggered along upward-thrown arcs; mid-flight the row form and card form cross-fade; they land with a tilt and a landing squash; the panel row slots collapse into dashed empty space | Bulk import / one-click onto the board: content migrates from list state to spatial state |
| B diagram-cascade tree build | The prompt is typed letter by letter (outline confirms when typing finishes; after submit, a light streak runs along the outline = generating), then a drip line from the prompt bottom connects to the root (gradient outline, the lead), then 2 children, then 4 grandchildren pulled out layer by layer from the top ports; elbow connectors lead with a comet head 10f ahead; the camera pulls back from a prompt close-up to reveal the full tree; once complete, the whole tree breathes once | AI generating structure diagrams/mind maps/ER diagrams: a tree grows from one sentence |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A tick | 14/24/34f one by one (cursor swift-arcs to each), spring(damping 11, stiffness 300) pop + check stroke drawn in 7f | The ticks are the "preview"; delete them all and the viewer does not know what will fly; ticking all on one frame reads as already-selected static |
| A takeoff stagger | button pressed at 52f, the three rows lift at 56/62/68f (4f: scale up 2% + shadow deepens) then take off (6f stagger) | Flying all on one frame reads as copy-paste; stagger >12f makes the last row look like a straggler; flying without lifting reads as being deleted |
| A flight interpolation | spring(damping 17, stiffness 95, mass 0.9); position follows a quadratic Bezier with the midpoint raised 220px; width/height converge 3f later | Straight-line flight reads as a pan, not "pouring out"; midpoint raised <100px loses the arc; size synced with position loses the "parent first, child after" weight |
| A form migration | row 626×104 to card 486×300, corner radius 18 to 24, rowOp fades out over us 0.08 to 0.4, cardOp fades in over 0.5 to 0.8 | The two sets of content must cross-fade offset in time; both states visible mid-way breaks the illusion |
| A landing tilt | −2.5 / 1.8 / −1.2°, 6f scaleY 0.97 squash-and-rebound on landing | All positive reads as a grid layout; >4° reads as a scattering glitch |
| A speed blur | SpeedBlur amount 0.32, max 14 (along the arc's velocity direction) | Flight segment only; returns to zero after landing |
| B typing | 0.95-1.2f per character, uneven; 1.7f pause on spaces; when done, the prompt bar outline turns purple to confirm, +4f the submit key is pressed | Even typing reads as a machine; without a confirm state there is no causal link between "done typing" and "start generating" |
| B camera | opens pushed in 1.3× with the prompt centered; after submit, a 72f smooth pull back to 1.0 | Without the push-in, the lower half of the frame is empty for the first 2s; the pull-back must run concurrently with the cascade, so the tree grows into the space the camera "backs out" of |
| B cascade timing | root = submit +14f, layer interval 22f, siblings in a layer staggered 5f; nodes spring(damping 14, stiffness 190), scale origin = top-edge midpoint (pulled out from the port) | Layer interval <12f reads as all at once; siblings on one frame read as copies; center scaling reads as a popup |
| B lines lead | SVG arc-elbow path (parent bottom port to midline to child top port) stroked over 16f ease-out, 10f ahead of the child node; a comet light dot at the line head | "Lines pull out nodes" is the source of causality; a line later than its node is just a touch-up |
| B closing breath | from last node +22f, scale 1 to 1.03 to 1 around the tree center (smooth, 28f), with the aurora behind brightening one step in sync | The breath is the period on "the tree is complete"; >1.06 reads as a zoom glitch |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not
  production final values; validate against real assets on first production use.
- Division of labor with chart-live-moves: that card is the liveness of the data chart itself (streamlines/dot
  matrix/exploding axes). Form B is the **birth process** of a structure diagram. A chart being alive is not the
  same as a chart being generated; do not use form B to animate an existing chart.
- Form A's row slots must collapse into dashed empty space. If the original position is intact after the rows
  fly off, "migration" degrades into "copy" and the meaning is lost.
- Form A's cross-fade window (rowOp gone before u≈0.45, cardOp lit after it) is the crux of avoiding a broken
  illusion. The spring overshoots and u can briefly exceed 1, so clamp every content opacity.
- Form B's breath origin must be the visual center of mass of the tree (demo 960,620), not the frame center;
  otherwise it reads as a whole-screen zoom.
- Form B's comet head samples points by path arc length: build elbows with SVG arcs (A command) rather than
  quadratic Beziers, so the length can be computed analytically and the line head stays attached to the stroke end.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/canvas-materialize-moves/
(DiagramCascadeBuild.tsx / PanelToCanvasMaterialize.tsx)
Original footage source: miro-promo 84-92s (form A) / 104-116s (form B)
