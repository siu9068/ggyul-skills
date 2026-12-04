---
id: ui-entrance/integration-hub-map
name: "Integration hub map"
summary: "The old page does one fast 180° flip (the side edge flashes for an instant) and lands as a new hub page; five integration app icons pop in on the same frame, then five rainbow light pipes connect on the same frame, with transport pulses flowing inside the pipes: \"turn to a new page, and the whole ecosystem plugs in at once\""
use: "Integration or ecosystem sections (one product connects to everything); version-renewal stories (an old page flips into a new one); a feature climax in a dark neon style"
duration: "Wind-up ~0.5s + fast flip ~1.2s + icons appear together, then pipes connect together, two beats ~0.7s + transport breathing ≥1.5s; whole section 4.5-5s"
energy: 4
tags: [flip, integration, hub, light-pipes, ecosystem, neon]
---

> Energy: the flip is the burst; the transport section is the afterglow.

## Intent
The flip means "a new era": the old document page flips a full 180° and becomes the new hub page. It must be
a complete flip, not a turn by some angle (ruling). The flip is **fast with a slowing tail**, done in one go
with no segmented pauses (the "constant speed" ruling: when the user said constant speed they meant no pauses, not literal
linear; a version that paused at the 90° side edge was cut). At the side edge it only "flashes once" (a 1-3f pulse; a
long glow plateau was cut). The connection is **two beats**: five icons pop in on the same frame (beat one), then
five pipes start drawing on the same frame and connect together (beat two). Together reads as "the ecosystem arrives at once"; a stagger
connecting one by one reads as negotiating one at a time (cut twice). Once connected, bright pulses inside the pipes loop in the icon-to-hub
direction; the "sense of transport" is what keeps the end state alive.

## Motion essentials
- Flip: rotateY 0→180°, 35f, Easing.out(cubic) (the first 41% of the time covers
  80% of the angle, with a long decelerating tail for a soft landing), a double-sided card (front old page / back new page)
- Side-edge flash: at ~90°, a 2f pulse bloom (0→1→0.25→0, back to zero within 4f)
- Two-beat connection: the five icons tIcon pop in on the same frame (flip landed +3f); at +10f the five pipes
  tPipe start drawing on the same frame, fully grown and lit in 9f
- Transport pulses: bright dash spots in the pipes loop in the icon-to-hub direction (speed ~4.6px/f,
  phases offset per pipe); once fully connected the hub page breathes lightly
- Background: dark purple noise + neon rectangles emerging as backdrop

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Flip duration | 35f (a 70f version was cut with "twice as fast") | <24f the two sides do not read; tail deceleration ratio about 60% of the time for 20% of the angle |
| Flip curve | ease-out, monotonic, no pauses | Side-edge pauses or segments were cut; strict linear with hard starts and stops was also cut: fast flip, slow tail |
| Side-edge flash | 2f pulse, back to zero in 4f | A long glow plateau was cut with "just flash once" |
| Connection rhythm | two beats: icons on the same frame, then +10f pipes on the same frame | Staggered one-by-one connection was cut twice with "appear at the same time, then connect at the same time"; a gap under 6f between the beats reads as one beat |
| Pipe growth | all grow in 9f | The 18f version was slow; pipes have different lengths but arrive on the same frame (normalized by each pipe's len) |
| Transport pulse | ~4.6px/f loop, phases offset | Static connector lines = no "sense of transport" (ruling); in-phase pulses read as flicker |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material; the parameters are a tuning starting point, not final production values.
  Validate against real material on first real use
- The timing ruling chain is fully on record: staggered connection ×2 was cut, then pipes together with staggered icons was cut, then
  the two-beat version passed. "At the same time" is this card's rhythmic identity
- Division of labor with glow-flyline-moves: that card is about the light effect of the flying lines themselves; this card is the narrative structure of
  flip + two-beat connection + transport, and the light pipes are only an element
- Division of labor with canvas-materialize-moves: that card is about canvas elements materializing; this card's
  core is the generational meaning of "an old page flips into a new one"
- Double-sided card implementation: horizontal/vertical lines with bbox=0 break SVG filters/gradients (ruling where three pipes
  vanished); define each pipe's gradient separately with userSpaceOnUse

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/integration-hub-map/
(IntegrationHubMap.tsx)
Original source footage: clickup-30.mp4
