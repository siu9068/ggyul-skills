---
id: data/gauge-readout-moves
name: Gauge readout moves
summary: Two gauge readout moves. needle-sweep-selftest (an ignition self-test where the needle swings across the full arc, then settles back to the true value) and tape-scroll-fixed-pointer (the pointer stays still while the scale tape scrolls past, with a sprint and a brake).
use: Dashboard opening ritual or performance metric reveal. A is for a multi-gauge power-on feel, B for a single metric making a big jump.
duration: "A 140f (4.7s) / B 150f (5s)"
energy: 4
tags: [data, gauge, dashboard, metrics, readout]
---

> Energy: Medium-high (mechanical ritual type)

## Intent
Turn "reporting a value" into a physical gauge action. A is a car's ignition self-test: three side-by-side gauges in a card
first "swish" their needles across the full arc (270°), the ticks they pass light up in sequence, then they spring back and settle on the real value.
Multiple gauges are staggered into a wave; on the frame they settle, the value below each dial pops out. Range lights up first, then the number is reported: an opening oath.
B is the airspeed tape grammar of an aircraft: the readout window and pointer are nailed to the frame's center line, and a scale tape spanning the full frame height scrolls past behind the window. It first crawls slowly against the old ceiling, then after the upgrade sprints
(peak ~100px/f), and at the end a spring brake brings an overshoot swing.
"The world moves, the needle doesn't": the size of the value becomes a visible distance traveled.

## Choosing between the two
| Move | How | Use |
|----|------|------|
| A needle-sweep-selftest | Face and outer ring light up, then the needle's outbound swing is 12f ease-out across the full arc (passed ticks light up in sequence and fade back within 24f), then a spring return with ~8° overshoot swing settling on the true value; three gauges staggered by 4f; on the settle frame the value below the dial pops in with overshoot and the metric name fades in; after everything settles, a self-test pill goes from Running self-test… to Ready to render | Dashboard opening / system-ready ritual |
| B tape-scroll-fixed-pointer | Full-frame-height scale tape translates: slow crawl pressing against the old ceiling line, the ceiling line breaks, anticipation pullback 5, sprint 22f (peak ~100px/f, vertical motion blur), spring brake with overshoot swing to the stop position, the new ceiling bug parks at the pointer; readout in the window refreshes in sync | Single metric big jump (performance doubled / quota raised) |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A swing amplitude | Full range 270°, returns as soon as it hits the top | Swinging only to the true value = no self-test ritual; full arc then settling back is what "range lights up first" means; ticks passed on the outbound swing (including the red zone) light up in sequence |
| A overshoot | Settles with ~8° swing back (spring damping back-solved from travel) | No overshoot reads as a digital watch; overshoot = the mass of a mechanical needle |
| A stagger | 4f per gauge (left, center, right) | Swinging in unison reads as copy-paste; stagger makes a wave |
| B sprint speed | 5px/unit, peak ~100px/f (big jump segment) | Too slow reads as a steady climb and "the world moves" falls apart; the longer the tape the bigger it gets, and the more it needs vertical motion blur |
| B brake | Spring overshoot (goes past, then bounces back to the stop) | The swing back in the original vocabulary is the source of the "clunk"; a dead stop wastes it |
| True stillness | ≥30f fully locked after stopping (A last gauge settles ~66f, B locks constants at 110f) | Needle-type shots must never drift at the tail |

## Known pitfalls
- The demo was tuned and passed on grayscale/placeholder assets. Parameters are a tuning starting point, not a final production value;
  on first real use, re-verify with real assets
- ring-close-overfill (ring closes with overfill) from the same batch got "revise and look again" with no note. The ring-progress type
  is pending a redo; do not rush to merge it in as a third move
- A's dials are self-drawn SVG (arc ticks + needle). When applying to a real dashboard in production, first look for an existing
  gauge component on the page to close up on; only build one if there is none
- Sound: A one "swish" for the needle swing + a "tick" on settle (each staggered gauge gets its own); B low-frequency
  rolling sound during the sprint, one dull "clunk" on the brake

## Reference implementation
upstream: repos/video-shotcraft/demos/data/gauge-readout-moves/
(NeedleSweepSelftest.tsx / TapeScrollFixedPointer.tsx)
