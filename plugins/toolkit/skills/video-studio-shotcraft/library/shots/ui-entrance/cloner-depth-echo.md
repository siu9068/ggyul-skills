---
id: ui-entrance/cloner-depth-echo
name: "Cloner depth echo"
summary: "Clone column: the main card instantly \"photocopies\" 7 semi-transparent copies that line up in a diagonal column into depth, hold for a beat, then all accelerate back into the original, merge, and bounce"
use: "Selling points about multiple copies, multi-tenancy, scale, or batch processing; tells \"one = many\" in a single shot"
duration: "138f (about 4.6s)"
energy: 3
tags: [clone, depth, echo, scale, 3d, merge]
---

> Energy: a display-then-collapse shot.

## Intent
A UI translation of the Spline/C4D Cloner vocabulary: one main card "snaps" out 7 clones
spaced evenly backward along Z (250px apart, opacity falling from 100% to 28%, the farther the more it is just an outline),
popping out in a stagger to form a column. Hold ~32f so viewers can count that "there are many". Then all of them ease in, accelerating back
into the original, and at the merge the original bounces to 1.06x and settles. The demo ties "one = many" to a concrete selling point:
one video-shotcraft render card (launch-film) × 8 shots; at the merge the 8 shot slots at the bottom of the card light up together, and the title lands "One prompt. / Eight shots.". Division of labor with depth-layer-moves parallax
(different content in layers): this is an evenly spaced ghost array of **the same content**, and its meaning is scale,
not space.

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Depth layout | Real 3D perspective, perspective 1500, vanishing point at top left (360,120); clone translateZ = −250·idx, plus dx=−58·idx / dy=−6·idx | **The critical point**: with pure translateZ and the vanishing point at center, the original hides all clones (nothing to see); move the vanishing point to a corner and receding alone lays the column out toward that corner |
| Clone count / spacing | 7 / 250px | Fewer than 5 does not read as a "column"; more than 9 and the tail blurs into a clump |
| Falloff | Opacity 100% to 28% linear; fill fades away leaving only the accent stroke; farther clones add 0 to 1.6px depth-of-field blur | Fainter and "more outline" with distance is the depth evidence; clones keep only the top bar + line chart + shot number, do not repeat the large readout (it stacks into a jumble) |
| Spread / pull back | Spring stagger 2.2f per clone (damping 15, one light overshoot); pull back with a strong ease-in over 10f, all in sync, plus drag blur by depth speed | The spread must stagger (photocopy feel), the pull back must be synced (collapse feel); the asymmetric rhythm is by design |
| Hold | 32f, with a very slow 2% camera push and slight parallax drift of the column | Too short and viewers cannot count "many"; fully static is a dead frame |
| Merge | Main card single sin pulse 1.06x + one accent stroke glow (14f decay); on the same frame all shot slots light up and the counter rebounds | A pull back without a bounce reads as a fade-out; the bounce is the evidence of mass |
| Counter | Bottom left 260px "×N", rolls one step per clone popped out (5f; the outgoing digit moves up and fades + vertical speed blur) | The counter turns "scale" from an image into a number; do not clip the rolling digits with overflow, or the glow gets cut into a box |

## Known pitfalls
- The demo was tuned on a handmade video-shotcraft render card (lime on dark); the parameters are a tuning starting point, not final production values.
  Validate against real material on first real use
- Clones must render back to front for correct occlusion; unmount when opacity ≤0.005
- Two other 3D candidates from the same batch (thick-slab turntable was dropped, corridor needs rework): pure display-type
  3D camera moves are of doubtful fit. This card passed because of the "spread then pull back" narrative action;
  in real use do not let it degrade into a static column display
- Sound: a string of small staggered "snaps" on the spread, one rising whoosh on the pull back, one solid "thud" on the merge

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/cloner-depth-echo/
(ClonerDepthEcho.tsx)
