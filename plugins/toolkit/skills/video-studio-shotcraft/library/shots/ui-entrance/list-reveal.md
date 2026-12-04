---
id: ui-entrance/list-reveal
name: "List reveal"
summary: "A vertical menu of 6 items scales into place one after another at 10f intervals and settles with a slight soft-back overshoot, while the whole list container drifts upward at constant speed throughout: the per-item entrance and the overall drift are two unrelated layers of motion"
use: "Entrances for navigation, sidebars, or settings panels; any UI section where \"the interface grows itself\"; also a low-energy base under narration setup"
duration: "About 4s (120f@30fps)"
energy: 1
tags: [list, menu, stagger, drift, sidebar]
---

> Energy: a steady beat with no peak; the drift keeps the frame from going dead.

## Intent
Item-by-item list fade-ins are among the easiest motions to make stiff: each item stops once it is done, and the frame is completely still between items.
This card's answer is to add a slow drift to the container that has nothing to do with the item entrances: locally items are "finding their place", globally the list is "breathing".
Viewers can read every item, and no frame from start to end is nailed still.

## Motion essentials
- The two layers are fully decoupled: the container `translateY(DRIFT/2 − DRIFT·f/(N−1))` only reads the global frame and is a constant drift across the whole clip
  (demo: 96px total in 1920 coordinates, +48 to −48, ≈0.8px/f); each item only reads its own local window and takes no part in the others' math
- Item entrance: start `2 + i·10f`, window 24f. A 10f stagger is one notch slower than a normal UI stagger: it is a "readable" interval,
  not a "quick spread" interval. The window is 2.4× the stagger, so 2-3 neighboring items move at once and the queue flows continuously
- The settle motion is scale-led: `scale(0.82 → 1)` with `translateY(44 → 0)` + focus blur 8px → 0.
  What viewers perceive is "from blurry to sharp, from small to full size", not "flying up from below"
- Soft overshoot `bezier(0.3, 1.18, 0.5, 1)` (~1.5%): a tiny amount whose job is to turn the landing frame from "stop" into "click into place"
- Follow-through: the icon settles 2f later, the right-side shortcut / badge 4f later; opacity `min(1, lin·2.2)`, fully solid by 45% of the travel
- The current item (Home) is the only highlight in the clip: a solid porcelain-white bar + one light sweep after it lands (Q4); the other items are dark graphite surfaces + hairlines

## Parameters (demo uses native 1920×1080 coordinates)
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Item count | 6 (Home…Sign out) | The last item starts at 52f and settles at 76f, leaving ~44f at the end for viewers; >8 items need a tighter stagger, or the last item eats into the ending |
| stagger | 10f/item | 10f is "each item readable"; down to 4f it becomes a single spread (a different technique), above 16f the beat falls apart |
| Item window | 24f | The window is 2.4× the stagger, so neighbors overlap; if they are equal, items hand off hard one at a time |
| Start scale | 0.82 | A size where it "already reads as an item"; <0.5 reads as popping from zero and gets confused with pop techniques |
| Start offset / blur | 44px / 8px | The offset must be smaller than the row pitch (92px row height + 14px gap), or items cut through each other |
| Overshoot | soft back ~1.5% | Small enough to be almost unreadable; switching to spring or a larger overshoot makes 6 consecutive wobbles look cheap |
| Container drift | constant 96px total (≈0.8px/f) | Total is 2× the item offset and speed is an order of magnitude slower, reading as "the frame breathing"; when the speed nears the item entrance speed, the two layers merge into one motion |
| Opacity slope | `min(1, lin·2.2)` | Down to 1 you see semi-transparent items over the background, especially dirty on a dark field |

## Known pitfalls
- The container drift is constant and runs the whole clip, and the last frame ends at −48px, not 0: this motion **does not return to rest on the last frame**.
  To loop it or align position with the next shot, replace the drift with a settling curve, or add a reverse ease-out at the end
- A different item count means recalculating the stagger: last item start `2 + (n−1)·10f`, plus the 24f window, and leave ≥30f for the ending
- Row width 700px, labels `nowrap`: Chinese or longer English labels run into the right-side shortcut, so widen when changing text.
  Total list height is ~644px; before adding items, check that the first and last items stay in the safe area after drifting (demo drift range y 188-928)
- The drift direction (up) and the per-item offset direction (44px→0, also up) are the same. This is intentional (same-direction stacking is smoother),
  but their speeds must stay an order of magnitude apart, or it reads as "floating up together" instead of two layers
- The title on the right only enters once the list is half laid out (46f): the opening gives the list as the only subject (Q5); otherwise viewers search back and forth between two places
- Icons are single-color line icons; only the current item uses a solid highlight and the unread badge uses an accent color. On a light interface, strokes and shadows need retuning

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/list-reveal/
(ListReveal.tsx: graphite dark field, a sidebar poster with the list on the left + a 120px title on the right)
