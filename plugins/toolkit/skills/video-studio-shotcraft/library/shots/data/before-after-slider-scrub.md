---
id: data/before-after-slider-scrub
name: Before/after slider scrub
summary: Before/after comparison slider. The "before" and "after" versions are stacked; the divider first whips fast, then scrubs slowly, and the new version "develops" wherever the bar passes.
use: Comparison segments for AI enhancement, optimization, or refactor features ("before vs after" told in one shot).
duration: "4-5s"
energy: 3
tags: [interaction, comparison, slider, reveal, before-after]
---

> Energy: Medium (the fast whip is the hit, the slow scrub is the reading period)

## Intent
The standard comparison grammar of AI image product launch films: the same frame in its "before" state (low contrast, grayish haze)
and its "after" state (the clear version) are stacked. A vertical divider with a round handle first whips from the left edge to 70%
(overshoot and bounce back), holds for a beat, then scrubs back at about 1/5 of the speed so the viewer can see the
difference. **The speed contrast between the fast whip and the slow scrub is the rhythm**: the fast whip announces "it changed",
the slow scrub proves "where it changed".

## Action phases
| Phase | Frame reference | Content |
|------|------|------|
| 1 Rest | f0-14 | Bar rests at 8%, frame is almost all "before"; f10-14 first pulls back left to 6.5% as anticipation |
| 2 Fast whip | 12f | 8% to 76% (out cubic) overshoot |
| 3 Bounce back | 12f | 76% to 70% |
| 4 Pause | ~18f | Let the viewer see the after clearly |
| 5 Slow scrub | ~48f | 70% to 40%, a second showing of the difference |
| 6 Freeze | last ≥40f | True stillness |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Speed ratio | Fast whip 12f vs slow scrub 48f, about 5:1 | Below 3:1 the rhythm contrast is not perceptible |
| Reveal | after layer clip-path inset, right edge follows the bar x | If the bar and the reveal edge drift apart, the trick is exposed |
| Handle | Round handle + speed difference drives a slight scaleX stretch (peak 1.18), returns to 1 automatically at rest | The stretch gives the handle the weight of "being whipped" |
| before treatment | Low-contrast gray haze version | A before that looks too bad is self-mockery; the "worse" state must be believable (real old version / unoptimized state) |
| Corner labels | BEFORE/AFTER labels placed in the content area | demo ruling: the first version covered the sidebar/avatar and broke the illusion |

## Known pitfalls
- The demo was tuned and passed on grayscale/placeholder assets. Parameters are a tuning starting point, not a final production value;
  on first real use, re-verify with real assets
- Both versions must have the same layout and the same camera position. Different layouts read as two pages and the comparison fails
  (same constraint as theme-switch-moves)
- In production, use real screenshots for both before and after (Q1): before is the real state with old data injected / the
  feature turned off. Do not hand-make a fake "deliberately ugly" before
- The slow scrub ends at 40%, not 0%: leave a strip of after frozen on screen (the conclusion stays visible)
- Sound: one whoosh for the fast whip + a light tick for the bounce back; the slow scrub is silent or has a very faint friction sound (S4)

## Reference implementation
upstream: repos/video-shotcraft/demos/data/before-after-slider-scrub/
(BeforeAfterSliderScrub.tsx)
