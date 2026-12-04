---
id: data/chart-live-moves
name: Live chart moves
summary: Three live-chart moves. oscilloscope-stream (curve written in real time at the right end, plus a sudden spike), unit-dot-swarm-regroup (a dot swarm migrates in three acts and forms a number), axis-rescale-shock (a new value bursts out of the chart frame and forces the y axis to rescale).
use: Data storytelling segments; respectively for "real time", "every number is a person", and "growth no longer fits".
duration: "165-192f each (5.5-6.4s)"
energy: 4
tags: [data, chart, dataviz, real-time, growth]
---

> Energy: Medium-high (the data is the plot)

## Intent
A chart is the plot, not an illustration. Shared premise of all three moves (tested ruling): **it must be a real chart context**,
with real axis labels, real data, real copy. Grayscale placeholder bars cannot test the expressive power of data storytelling.
A oscilloscope stream: the curve's write point is pinned at the right end and rises and falls, old data flows out of frame to the left, and midway there is one
sudden spike (amplitude 2.2×, the readout jumps large and turns the accent color). "Real time" goes unsaid, and there is also an event;
B dot swarm regroup: 320 dots (each dot ≈ 40 renders) scattered, then gathered into three clusters (floating real labels Promo / Launch film /
Explainer), then lined up into columns (real axis labels), then gathered into a large dot-matrix number "12,847".
The same batch of dots: the viewer can follow one and watch it return to formation;
C axis burst: a line climbs normally, a new value breaks through the chart's ceiling rule and bursts out 226px (an accent-colored thick line
pushes into the title area and crashes into the KPI number at top right), holds half a beat, then the y axis rescales with a "whoosh" (old ticks fly out / new ticks slide in / grid
gets denser / the old line flattens into a horizon). The new value drops back and pops a real-value label. "The axis can't hold it" acts out growth.

## Choosing among the three
| Move | Core action | Use |
|----|----------|------|
| A oscilloscope-stream | Sampling window shifts 8px/f + Gaussian pulse spike (with precursor/aftershock) + braking to true stillness + slow push toward the spike after braking | Monitoring / real-time products: a system that is "alive" |
| B unit-dot-swarm-regroup | Three-act spring staggered migration (stiffness 150, damping 13, stagger 8f), clusters packed tightly in a sunflower spiral, final act forms a number in dot matrix | User count / composition stories: "each dot is a person" |
| C axis-rescale-shock | Bursts 226px past the ceiling (rule breaks + debris) + three-way rescale (ticks swap / grid densifies / old line flattens) + 10px shake | Growth curve highlight: "off the charts" made literal |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Real context | Real title / real axis labels / real units / real readouts | **Prerequisite for inclusion**: the grayscale versions of all three were cut; after switching to real context all three passed |
| Lead role | Accent color marks the event / lead (demo: A coral-red spike, B cobalt-blue Launch film cluster, C terracotta burst segment) | All gray, nobody can tell "where the point is" |
| A flow speed | 8px/f | 5.5 is already perceptible, 8 is clearer; waveform must be a pure function, no randomness |
| B dot count / dot size | 320 / 20px diameter (stretched into a capsule by speed during migration, capped at +20px) | Too few dots cannot form a number, too small and individuals vanish; stretched too long and it smears into one mass |
| C burst amplitude | 226px outside the ceiling rule | The 80px version is not "bursting" enough; actually pushing into the title area is what gives the sense of an accident |
| Ending | All three need ≥36f of true stillness | A data chart drifting at the tail reads as not finished playing |

## Known pitfalls
- The demos were tuned with video-shotcraft's illustrative render data (A dark-blue oscilloscope screen, render farm fps; B porcelain-white infographic, render volume by film type;
  C sand-colored Swiss poster, monthly render volume). The numbers are illustrative. Parameters are a tuning starting point, not a final production value; on first real use, re-verify with real assets
- Readouts / ticks / labels in all three are sized for the final film (≥32px, main readout 120-176px); the chart fills the frame instead of shrinking inside a card
- The three moves are three independent techniques, not a bundle. When two or more are used in the same film, each ≤1 time and in separate segments
- A's spike event and C's rescale can only happen once; repeating them cheapens them
- B's final number glyphs must be computed by hand in advance (number of dots = number of glyph points, all used, for a clean result; the reference implementation samples single-stroke skeletons at equal arc length with a double row along the normal, exactly 320 dots with no overlap)
- Division of labor with dataviz-landscape-open (abstract data landscape opener): that one is opening atmosphere,
  these three are concrete data arguments inside a segment
- Sound: A one warning tick on the spike; B one whoosh per migration act; C one riser as it bursts out of the frame,
  and one "crash" for the rescale

## Reference implementation
upstream: repos/video-shotcraft/demos/data/chart-live-moves/
(AxisRescaleShockV2.tsx / OscilloscopeStreamV2.tsx / UnitDotSwarmRegroupV2.tsx)
