---
id: data/scroll-brake-moves
name: Scroll brake moves
summary: Two long-scroll hard-brake moves. changelog-scroll-brake basic version (high-speed long scroll, exponential deceleration to a precise stop, target lifts) and brake-reticle-lock combo version (reticle locks on in the same frame as the hard brake).
use: Changelog / release history / long list segments ("we keep shipping, and today's entry is the biggest"); use B when the stop point needs a stronger hit.
duration: "A 4-5s / B 5s"
energy: 5
tags: [rhythm, data, scroll, changelog, brake]
---

> Energy: High at the start, medium at the close (speed contrast type)

## Intent
Linear changelog video grammar: a whole year of update logs sweeps past at high speed as one long scroll
(smeared into color bands), decelerates exponentially and brakes precisely on this release's entry. That entry lifts off the surface
and highlights while the rest dims. The density says "we keep shipping", the hard stop says "today's entry is the biggest".
B is a combo variant: **in the same frame** as the hard brake, four L corner brackets fly in from off-screen and bite down to lock onto the stop
entry. The brake's "clunk" and the bite's "click" stack on the same frame and resonate (the combo's lifeline:
bracket launch frame = list's first stop frame; if offset, it degrades into two moves placed side by side).

## Choosing between the two
| Move | How | Use |
|----|------|------|
| A changelog-scroll-brake | translateY sweeps ~2400px (cubic-bezier(.45,0,.06,1): reaches full speed in ~5f then a long-tail exponential deceleration, 50f total); vertical directional blur driven by frame-to-frame displacement difference (×0.32 capped at 30px, clears to zero automatically once stopped); stop row scale 1.03 lift + shadow + 2px accent-color stroke, others fade to opacity 0.38 | Basic version for changelog segments |
| B brake-reticle-lock | Scroll in three stages: sin-in acceleration, then cubic-out hard deceleration overshooting +30px, then bounce back to settle; vertical directional blur = v×0.15 capped at 32px; brackets fly in from off-screen at ±620/±320 with Easing.back(2.4) and bite; highlight completes within 6f, label pops with back(2.6) | Highlight segments where the stop needs a stronger hit |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Deceleration curve | A fast start + long-tail deceleration (bezier .45,0,.06,1); B adds "overshoot 30px and bounce back" | Constant-speed scrolling reads as a marquee; B's overshoot bounce is the source of the "clunk" |
| Blur driver | Frame-to-frame displacement difference `|p(f)-p(f-1)|` × coefficient | Hand-keyed blur keyframes will never match the speed; the difference method is frame-deterministic (the pattern is now in assets/lib/helpers/motion.ts velocityAt) |
| Row height rhythm | Three staggered heights 72/94/116 | Equal row heights sweeping at speed give color bands with no rhythm |
| Stop position | Target row stops at the vertical center of the frame | Stopping off-center reads as an accident |
| B resonance frame | Bracket mount launch frame = the frame the list first stops (strictly the same frame) | The combo's lifeline; off by 2f or more and it falls apart |

## Known pitfalls
- The demo was tuned and passed on grayscale/placeholder assets. Parameters are a tuning starting point, not a final production value;
  on first real use, re-verify with real assets
- Division of labor with timeline-travel: this card is a vertical list braking to stop on "the latest",
  that card is horizontal timeline travel looking at "history". When both are used in one film, separate them in time and use each ≤1 time
- Entries in the high-speed segment do not need real readable text. They smear into color bands anyway, so gray placeholder blocks are fine;
  the stop entry must have publication-grade real content (Q10)
- Dimming the other rows to 0.38 after the stop is a composition move: do not dim to 0 (the context disappears)
- Sound: low-frequency riser under the high-speed segment, one impact on the hard brake; B adds one "click" on the bite frame
  (same frame as the impact, different voice)

## Reference implementation
upstream: repos/video-shotcraft/demos/data/scroll-brake-moves/
(BrakeReticleLock.tsx / ChangelogScrollBrake.tsx)
