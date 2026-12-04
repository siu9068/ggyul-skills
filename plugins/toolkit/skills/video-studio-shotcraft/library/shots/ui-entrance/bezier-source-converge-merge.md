---
id: ui-entrance/bezier-source-converge-merge
name: "Bezier source converge merge"
summary: "Four source nodes on the left each have a thin bezier curve to one shared convergence point on the right; the curves draw on left to right with a stagger, the nodes slide along their own curves toward the point and shrink to nothing with a three-stage acceleration, accent data packets slide along the paths throughout, and after the merge the curves erase backward from the left end, leaving only the brand mark (demo: the video-shotcraft lens mark on a white porcelain disc)"
use: "The core mechanism shot for \"multi-source integration / unified access / data aggregation\"; explainer sections for integration, aggregation, and single-entry products"
duration: "About 5.6s (168f@30fps)"
energy: 3
tags: [bezier, converge, merge, draw-on, data-flow, integration]
---

> Energy: a long, slow push held alive by packets sliding along the paths; the moment of absorption is the only small peak.

## Intent
"We unified four sources" is an abstract sentence. This motion turns it into a physical process you can watch: first build four separate
paths (draw-on means "connected"), then the four sources actually travel along those paths into one point and get absorbed (shrinking
to 0 means "swallowed"), and finally the paths are erased, leaving only the brand mark ("now there is only one"). Each of the three beats has a clear
start and end, so viewers read the cause and effect without narration.

## Motion essentials
- Path geometry: each path is `d = "M -22,y L 74,y C 186,y 214,120 332,120"`. It starts outside the frame at -22,
  x=74 is where the source node rests, then a cubic bezier bends toward the convergence point (332,120). The four paths differ only in start y
  (36/92/148/204), so their curvature differs naturally, and so do their entry angles
- Draw-on uses `stroke-dasharray = len` + `dashoffset = len*(1-draw)`, `seg(t, 0.04+i*0.045,
  +0.17, E.outQuad)`. The 0.045 stagger makes the four lines look connected one after another, not lit all at once
- Nodes are positioned with `getPointAtLength`: x=74 is exactly the end of the straight segment, so the path fraction is calibrated directly
  as `f0 = 96/len` (the old 40-step scan was not precise enough and the four nodes would not line up in a column). At runtime `frac = f0 + (1-f0)*conv`, `conv = seg(t, 0.34, 0.74, E.inOutCubic)`.
  The nodes travel **along the real curve**, not by interpolating between two points
- Three-stage shrink: while `conv < 0.75`, 44 to 15px (slow thinning); when `conv ≥ 0.75`, 15 to 0px (the last
  quarter of the travel drops everything). The size change rate in the back stage is more than 4 times the front stage, and that is the "sucked in" acceleration.
  Font size shrinks with it as `size*0.26`, so labels stay attached to their nodes
- Data packets: `pkCycle = (seg(t, 0.1, 0.74, E.linear)*2) % 1` runs two whole cycles, each path adds an
  `i*0.13` phase offset. Opacity uses `1 - |cycle-0.5|*0.6` so a packet is brightest mid-path and faint at both ends,
  which avoids packets popping into existence at the start
- Erase: `erase = seg(t, 0.78, 0.9, E.outQuad)` pushes dashoffset negative (`-erase*len`),
  so the dash retreats from the **start** end, the opposite direction of the draw-on, which reads as "paths withdrawn"
- Badge: `seg(t, 0.16, 0.26)` fades it in and scales it from 0.7 to 1. At the moment of absorption (0.7 to 0.78 outBack adds 12%,
  0.78 to 0.86 outQuad brings it back) it does one receive pulse. At the end the `endCap` caption fades in after 0.84

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Source count | 4 paths (y=36/92/148/204, spacing 56) | 4 is the sweet spot where curvature differs clearly without tangling; >6 the middle beziers nearly overlap and entry angles become indistinguishable |
| Draw-on | start `0.04+i*0.045`, window 0.17, outQuad | The 0.045 stagger is about 7f; setting it to zero reads as four lines brushing on together and loses the "connected one by one" meaning |
| Converge window | 0.34 to 0.74 (inOutCubic) | 40% of the clip, the main section; the slow start of inOut is "starting up", the slow end is "arrived". Switch to linear and it becomes a constant-speed conveyor belt |
| Three-stage shrink | 44 to 15px (first 75%) to 0 (last 25%) | The later the 0.75 knee, the more sudden the suck-in; moving it to 0.5 makes it "shrinking all the way" and the absorption moment is lost |
| Packet cycles | 2 whole cycles (0.1 to 0.74 linear) | Must be a whole number of cycles or the last frame leaves a packet mid-path; raising to 4 reads as a rushed data stream and overlaps nodes more often |
| Packet phase offset | `i*0.13` | Staggers the packets on the four paths so they do not line up and enter together; 0 shows four packets marching in step, like a departure signal |
| Erase | 0.78 to 0.9, negative dashoffset | Done in 12f; the erase must come after all nodes have vanished (conv=0.74 ends, nodes fade before 0.92), otherwise the line goes first and nodes hang in the air |
| Badge pulse | outBack +12% (0.7 to 0.78) then back (0.78 to 0.86) | 12% is the "received" magnitude; >25% steals attention from the convergence itself |

## Known pitfalls
- `getTotalLength` / `getPointAtLength` only work after the SVG is attached to the document and laid out. The code uses a `ready` flag
  and does it in a first-frame `prime()`. When porting to Remotion, the first-frame render may not get the
  length (the fallback is `|| 380`). Safer: compute after `useEffect`/layout, or precompute a
  constant table; otherwise the first frame shows a misaligned jump
- `f0` is calibrated directly by the straight segment length 96 (`96/len`). The old version used a 40-step linear scan with only 1/40 precision, so the node rest position
  drifted off 74 and the four nodes would not line up. If you change the path (especially the straight segment length), update this calibration too
- Node opacity only starts fading after `conv > 0.92`, while conv reaches 1 at t=0.74, so nodes vanish by shrinking to size 0, not by fading.
  This is intentional (being sucked in should not fade), but if you move the three-stage
  knee later, nodes will disappear abruptly while they still have size
- Nodes are white porcelain placeholder circles with gray line icons (demo: page screenshot / shot card / code / sound, four kinds of material; the gray steps only separate the four paths). In production you can swap in real source
  logos. Keep the accent color for packets and ripples only; do not color the nodes, or they take the visual focus from the convergence point. The mark at the convergence point should sit on an opaque
  disc: curve ends and packets all land at the center of the convergence point, and an open-shaped mark (such as the lens viewfinder) placed directly there shows line ends through its gap
- The convergence point (332,120), the SVG viewport 440×240, and `overflow:visible` are one bound set of coordinates. Changing the canvas
  ratio means re-marking everything; the path start at -22 relies on `overflow:visible` to show the part outside the frame
- The caption "From screenshot to showreel" (video-shotcraft tagline) appears after 0.84. If narration is added, this line's
  entry should align with the spoken word, not with an animation keyframe

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/bezier-source-converge-merge/
(BezierSourceConvergeMerge.tsx)
