---
id: data/timeline-travel
name: Timeline travel
summary: Horizontal timeline move. The camera accelerates along a horizontal tick axis past version ticks; at each tick a card springs up and pauses briefly; at the last tick it brakes hard and pushes in.
use: Changelog / milestone / history segments (another way to shoot "we keep shipping"). Division of labor with scroll-brake-moves. That card is a vertical list hard brake, this card is horizontal time travel.
duration: "4-5s"
energy: 4
tags: [camera, data, timeline, changelog, history]
---

> Energy: Medium-high (an accelerate-then-hard-brake rhythm shot)

## Intent
Shoot the product's version history as a journey along a timeline (ruling from the title sequence of "The Kingdom"):
the camera moves sideways in three speed changes, slow start, sprint, hard brake. The v1.0/v2.0/v3.0 ticks sweep past in turn,
and as each tick passes, its card springs up from the tick line. History flashes past outside the window,
then it stops hard on "today" and pushes in. The speed itself says "we grew fast", the hard stop says "now matters most".

## Action phases
| Phase | Frame reference | Content |
|------|------|------|
| 1 Rest | f0-12 | Empty axis + first tick holds |
| 2 Accelerated sweep | ~f12-100 | World layer translateX with segmented easing: slow start, then sprint, then hard brake over the last 12% |
| 3 Card pop | During the sweep | Card starts springing 6f before the camera sweeps past its tick (spring damping ~11, visible overshoot), stands up with scaleY using its bottom edge on the axis |
| 4 Hard stop and push in | 10f from the stop frame | scale 1 to 1.28 pushes in on the last tick (out cubic), followed by stillness ≥30f |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Speed curve | Input breakpoints [0,0.15,0.88,1] to output [0,0.055,0.9,1] | If the middle is not fast enough there is no "journey" feel; constant speed throughout is a cheap PPT |
| Pop timing | Card pops 6f before the camera reaches the tick, back-solved from camXAt | Popping on arrival means the viewer already missed it; too early reads as a preview |
| Tick density | 3-5 major ticks + several small minor tick dots | Minor tick dots are the reference for the sense of speed; remove them and you cannot feel the speed |
| Hard stop push in | 1 to 1.28 / 10f | Without the push in, the hard stop only says "stopped"; the push in says "arrived" |

## Known pitfalls
- The demo was tuned and passed on grayscale/placeholder assets. Parameters are a tuning starting point, not a final production value;
  on first real use, re-verify with real assets
- When the mid sprint is fast enough to blur the cards, CameraMotionBlur can be layered on (wrap only the fast segment, round #8 ruling)
- Budget the post-stop stillness up front: the first demo version had only 25f of stillness and failed; only moving the stop frame earlier made it enough.
  When laying out the timeline, reserve ≥30f at the end first, then work the travel backwards
- Each card that springs up is an information slot: in production put a real version-highlight screenshot / one-line summary there,
  and the sweep speed must keep at least the last two readable (same source as Q6)
- Sound: one light tap per card pop, one impact on the hard stop (same source as S2)

## Reference implementation
upstream: repos/video-shotcraft/demos/data/timeline-travel/
(TimelineTravel.tsx)
