---
id: rhythm/sakuga-timing-shift
name: "Sakuga timing shift"
summary: "On threes to on ones. The element first moves in flipbook jolts of one step every 3 frames, then at the climax switches to a smooth frame-by-frame dash; the sudden change in frame-rate quantization is itself the attraction."
use: "Emphatic movement of a single element (card entrance, a metric crossing the line); sections that need a \"handmade feel to climax burst\" contrast."
duration: "150f (5s)"
energy: 4
tags: [ui-entrance, sakuga, frame-rate, anime, stepped-motion, rhythm]
---

## Intent
The library already has timeline manipulation in speed-ramp-freeze's freeze and unfreeze, and in hit-counter's local hit-stop. This card is a different kind: **what changes is the frame rate itself, not the speed**. In the jolting section the driver frame is q=floor(f/3)*3, so the element moves one step only every 3 frames (a 10fps flipbook). From the switch frame on, the raw f drives it frame by frame for a smooth dash. The bluntness of on threes and the smoothness of on ones cut against each other on the same screen: the timing performance of Japanese animation (shooting on 3s / on 1s). The jolting section reads as handmade, not low quality, and the switch point marks the climax.

## Motion essentials
- Jolting section: q = Math.floor(f/3)*3 as the driver frame, position linear X 140 to 1180, 16 key drawings, about 69px per step. The pose freezes with q: sin(q) rotate ±5 degrees + alternating squash/stretch (0.97/1.035) + alternating small high/low hops (-18/-2px). Each step looks different.
- Switch at f48: two "impact frames" (the frame inverts to an ink background + speed lines focused on the card) mark the climax. After that the raw f drives it continuously, Easing.out(poly(4)) high initial velocity dash back to center + 40px overshoot + 6f rebound, landing with scaleX 0.92 / scaleY 1.07 squash.
- Motion stretch in the dash section is driven by the velocity from position differences (scaleX peak about 1.3 / scaleY 0.9). Behind it, 9 horizontal tapered ink speed lines with length proportional to speed, **conditionally mounted**: removed when speed is low.
- The timing change is labeled in three synced places. Corner badge "ON 3s / 3コマ打ち" to "ON 1s / 1コマ打ち" (pop 1.25x; the hand-drawn underline is redrawn every 4 frames to boil, frozen after f=108). The bottom "exposure sheet": on threes writes a drawing number only every 3 cells, with a vertical line in the cells between (= hold the previous drawing); on ones has a number in every cell. The viewer directly sees how many drawings per second.
- Visuals: a paper look animation sheet (registration holes, light-blue pencil safe frame / crosshair). The subject is a video-shotcraft product card with 5px ink lines + hard-edged cel shadow (30fps · every frame, crafted). After f74, the hold section has a very slow 2% push-in.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| timing | jolting section floor(f/3) (on threes) | /2 the jolt is too weak; /4 or more reads as a frozen player |
| per-step displacement | about 69px (back-calculated from total travel 1040 / 15 steps) | <30px reads as lag and dropped frames, not a jolt; this is the crux |
| pose between steps | sin(q) rotate ±5 degrees + alternating squash/stretch + alternating small high/low hops | A pure-displacement jolt with no pose change looks like a bug, not a flipbook |
| switch frame | f48 (jolt:dash about 3:2) | The switch must complete in one frame; any tweening ruins the "timing change" feel |
| dash easing | Easing.out(poly(4)) + 40px overshoot + 6f rebound | The initial velocity must be fierce, for maximum contrast with the jolting section |
| close | hold 70f after landing (only a very slow 2% push-in), corner badge boil frozen at f108 | Leftover boil ruins true stillness (same family as the feTurbulence unmask ruling) |

## Known pitfalls
- The demo was tuned with a hand-made animation sheet + cel card. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- The impact frames are a full-frame hit (counted under R4). A shot gets it only once, at the switch point, and only for 2f.
- Single time manipulator per shot ruling: mutually exclusive with speed-ramp-freeze / hit-counter hit-stop. Only one thing can touch the timeline in a shot.
- Each step in the jolting section must move >=30px for the "jolt" to read. Micro-step jolts read as dropped render frames; this is the crux of the card. If the step size is too small, shorten the total duration in exchange for bigger steps.
- The switch point must be labeled (corner badge "ON 3s" to "ON 1s", exposure-sheet cells, or a hit sound, sound-design §4.5). Without a label the viewer only feels "it got faster" and cannot read "the timing changed".

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/sakuga-timing-shift/
(SakugaTimingShift.tsx)
