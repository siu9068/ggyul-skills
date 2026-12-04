---
id: effects/spotlight-sweep-moves
name: Spotlight sweep moves
summary: Three dark-scene spotlight reveal styles. A wake-sleep sweep (lit where the light arrives, dark once it leaves), B edge-glow pan (purple light hugs and seeps in from the UI edge while the spotlight moves right at constant speed), C corner constant-speed reveal (a radial spotlight expands from a corner at constant speed until the whole screen is lit). UI showcase in a black scene where light is the narrative.
use: Introducing UI panels or feature areas one by one in a dark-toned brand film; "lighting up" the interface as a black-scene opening; light transitions between sections.
duration: "3.5-4.5s per style; A/B can be chained into a tour section"
energy: 2
tags: [ui-entrance, transition, spotlight, dark-scene, reveal]
---

> Energy: Medium-low (restrained, mysterious; the hit is the instant something "lights up")

## Intent
In a black scene the viewer can only see what the light shows them, so the spotlight is lighting, camera move, and edit all at once:
whatever the light reaches enters, and when the light leaves it exits. All three styles share the identity element of an "edge-hugging purple glow light line"
(the line runs along the UI border/logo/top edge, and the glow must be bright and soft; it is light "stroking" the
interface, not a stroke-draw animation). The crux is **constant speed**: the spotlight's movement/expansion
is strictly linear. Easing gives the light "intent"; only constant speed reads as the mechanical sweep of a searchlight
(style C ruling: linear but with too large a final radius = saturated within the first 1/4, and it still does not look constant speed).

## Motion essentials
**A wake-sleep sweep** (glow-wake-sleep-panel): a radial reveal mask follows the light head from left
to right at constant speed, everything outside it is black; a purple light line on the top edge with three glow layers (blur26 wide soft +
blur9 middle layer + bright core + pink offset layer) travels in sync with the sweep, rim-lights the logo with boxShadow as it passes,
and lights a vertical afterglow at the right edge; at the end, the light leaves and the panel sinks back into darkness. It wakes and it sleeps.
**B edge-glow pan** (slide-spotlight-pan): the light line is anchored to the panel edge (first around the
upper-left vertical edge, then after the corner it travels along the top edge), and the purple halo seeps into the inside of the UI top (light seeping into the interface from its edge);
the spotlight head moves right at constant speed revealing, while the panel slides left at constant speed = a camera pan right.
**C corner constant-speed reveal** (corner-spotlight-reveal): the radius of a radial spotlight from the upper-left corner
expands strictly linearly; what it reaches is revealed, what it does not stays black, and it ends fully lit (light as the transition).

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Spotlight move/expand | linear throughout, zero easing | **Constant speed is the crux**: zero easing throughout; adding ease reads as the light having subjective intent |
| Style C final radius | covers the full screen exactly at the end of the shot (1300@1080p/100f) | Too large a final value = early saturation and fake constant speed: sampled brightness must climb smoothly the whole way (measured 8/46/101/…/238) |
| Edge light-line glow | 3-4 layers (blur26+blur9+bright core+pink offset) | Too few layers reads as a thin outline stroke; the glow must be bright and soft enough to be "light" |
| Light-line anchoring | strictly hugging the UI edge/top edge/logo | A light line that drifts off the edge = loses the meaning of "stroking the interface" (style A rework ruling: lost positioning sent the purple light to the bottom edge) |
| Reveal mask | radial gradient, hard edge slightly softened (feather ~15%) | Too hard an edge looks like a circular mask; too soft and there is no line between "lit / not lit" |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not a production-final value;
  on first real use, re-verify against real assets
- Division of labor with light-play-moves: that card is light play on elements/text
  (sheen/glow breathing); in this card the light is **camera move and edit** (reveal/exit/transition),
  and the light decides what the viewer sees
- Three-style redo ruling: the spotlight sweep must travel with the edge light line (v1 had only the reveal mask and was sent back with
  "change it and show me again"; a bare spotlight has no identity, and the edge-hugging purple light is the signature of this technique)
- In the original film (clickup-30) the light line has a brief rainbow chromatic split at the corner, which the demo does not do; in real use you can
  add a 1-2f chromatic layer on the corner frame for texture

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/spotlight-sweep-moves/
(CornerSpotlightReveal.tsx / GlowWakeSleepPanel.tsx / SlideSpotlightPan.tsx)
Original film source: clickup-30.mp4
