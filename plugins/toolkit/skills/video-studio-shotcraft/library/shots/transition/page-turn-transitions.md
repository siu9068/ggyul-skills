---
id: transition/page-turn-transitions
name: Page turn transitions
summary: "Whole-page solid-block transition. barn-door-split: the old page splits in half like double doors and slides out while the new page comes up to meet the viewer."
use: "Chapter-level page changes, a \"turn the page\" ritual between two large sections where new replaces old. Division of labor with the shot-transitions family (camera handoff): that is \"a drone flies over\", this is \"the page itself is a physical object\"."
duration: "single style 150f (prior state setup 30-40f + transition 24-40f + follow-through and ending >=70f), about 5.0s"
energy: 4
tags: [transition, page-turn, barn-door, chapter-change, reveal]
---

## Intent
The three shot-transitions styles and transition-travel/hidden-cut all treat the page as a "scene" that the camera moves between. This card treats the page as a **physical object**: it has thickness, weight, and can split open. The solid-block metaphor has a stronger sense of ritual and suits chapter-level page changes (feature A done, now feature B) rather than shot-level small handoffs. Double doors mean "the old makes way": the old page tears open from the middle and slides away, and the new page rises to meet you from underneath, implying replacement. It is dedicated to new replacing old.

## Style selection
| Style | How | Use |
|----|------|------|
| A barn-door-split | The old page is two 960px overflow containers aligned and joined, which simultaneously slide out of frame with an outward ease-in acceleration (horizontal motion blur by speed). Light from the new page shows through the gap: the 10px cut face on the doors' inner edges is lit, the door faces near the gap are warmed by the light, and the new page rises with one overexposed light beam, scale 1.08 to 1. The demo is a same-layout video-shotcraft version change: a cool gray "Shotcraft 3" old page to an ember "Shotcraft 4" launch page (eyebrow carries the lens-engraved logo), with data rolling from old values to new (illustrative values) | New replacing old: before/after a redesign, plan A to plan B, version releases |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Foreshadow | Before splitting, a hairline bright line (with glow) draws up and down from the midpoint of the center seam (20-30f); at 30-40f the gap eases in from 0 to 16px into a slit of light | Splitting straight away leaves viewers unsure where the split point is; a hard on/off flash line reads as a render glitch |
| Slide out | Each translateX ∓1000px / 24f, bezier(0.42,0,0.8,0.25) accelerating | Ease-out slide-out reads as "pushed away"; only ease-in reads as "making way". quart-in is too violent and reads as "stops, then vanishes on the last frame" |
| New page rising | scale 1.08 to 1 (snappy 36f, starting 2f after the doors); the overexposed beam decays over ~30f as the doors recede; old and new pages share the same layout and slots | If the old and new layouts differ, "replacement" cannot be read |
| Torn edge | 10px lit cut face on the inner edge (light to accent color to dark) + 620px light wash on the door faces near the gap (screen); doors cast no shadow onto the new page | Without the edge, the two halves read as an ordinary left-right wipe; doors casting shadow into the gap turn the light gray |
| Ending | After the new page settles, follow-through action (data rolling / checklist ticking) + hold >=30f; during the hold the camera pushes in very slowly 1.5-2% | R1 |

## Known pitfalls
- The demo was tuned on pages handmade for the shot. The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- One style per seam, same rule as shot-transitions. Solid-block transitions are heavier than camera handoffs: **at most 2 per video**. Two consecutive seams with solid blocks read as PowerPoint page flips.
- The two halves must be **aligned and joined with no seam** (right half inner layer translateX(−960px)). A visible seam at rest gives it away; with real screenshots watch rounding on odd widths.
- Both pages need >=30f of still setup / ending before and after the transition. If both ends are moving, the solid-block feel drowns in motion.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/page-turn-transitions/
(BarnDoorSplit.tsx)
