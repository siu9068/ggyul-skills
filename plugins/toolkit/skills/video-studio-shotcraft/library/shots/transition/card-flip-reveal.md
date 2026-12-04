---
id: transition/card-flip-reveal
name: Card flip reveal
summary: A 3D flip reveal for feature cards. Each card turns 180 degrees on the Y axis; as the front UI passes the thinnest edge-on point, a lit band moves with the angle, and the back reveals a large conclusion number. The cards flip one by one in a staggered sweep across the row.
use: Paired "feature to result" storytelling, where a row of feature cards flips one by one to show each metric or conclusion; element-level transition card.
duration: "150f total (~5s, including hold); per card 4f anticipation + 16f flip + ~10f spring settle, three cards staggered 12f"
energy: 4
tags: [transition, flip, 3d, data, reveal]
---

## Intent
The library's existing "flip" family includes the wipe-transitions venetian blind (blades flip one strip at a time, about changing pages). This card is a **semantic flip**: the two sides of one card are a cause and effect pair. The front is the feature UI, the back is the number it produces. The flip itself answers "so what?", the standard grammar of Apple bento sections. Staggered 10f one after another across a row, three cards give three number beats that read as "results announced in a row".

## Motion essentials
- perspective 1600px + transformStyle preserve-3d; each face has backfaceVisibility hidden, and the back is pre-rotated rotateY(180deg).
- Three flip phases: 4f anticipation (lean back the opposite way to -10 degrees, ease-out), then 16f bezier(0.55,0,0.3,1) accelerating to 194 degrees (14 degrees overshoot), then a physical spring (damping 15) back to 180 degrees. During the flip, translateZ lifts 60px (sine envelope).
- **Lighting**: each face is shaded by its angle away from front-facing (`(1-|cos θ|)` darkening, dark face 0.55 / light face 0.4). Within the edge-on range 56 to 124 degrees, a narrow lit band sweeps from the card's left to right with the angle, its strength a triangle envelope peaking at 90 degrees (the thinnest moment). Only highlights tied to angle read as "light sweeping across a turning face". It is physical lighting, not an extra glint effect.
- **Front and back inverted**: in the demo the front is a dark feature card (graphite dark scene) and the back is a porcelain-white conclusion card, so flipping goes from dark to light. After all three flip, the frame goes from a row of dark cards to a row of white number posters. The 158px number on the back settles from 1.08 to 1, the conclusion label rises 4f later, and the "before / after" comparison bar above it shortens after settling.
- Space: the cards stand on a dark mirrored floor. Each card has a vertical mirror reflection that flips in sync (mask fade 26%, opacity 0.22), and the contact shadow width scales with the projected width |cos θ|.
- Stagger delay 12f per card. After all flips, true stillness >=40f (demo: hold 78f after 72f). The camera pushes in very slowly from 1 to 1.03 throughout.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Flip duration | 4f anticipation + 16f flip + ~10f spring | <14f and the edge-on moment is invisible; >28f reads as slowly turning; cutting the anticipation reads as being knocked away, not "flipping" |
| Overshoot | 194 to 180 degrees (14 degrees), spring damping 15 | No overshoot reads as a stiff stopwatch stop; damping <12 bounces twice and reads as jelly |
| Lighting | Face darkening <=0.55 + narrow edge band peaking @90 degrees | Peak off 90 degrees reads as a texture error; only the sweep without face darkening reads as a white stripe stuck on |
| Stagger | 12f per card, <=4 cards | Flipping all at once reads as a whole wall flipping, and the one-by-one "results in a row" rhythm is gone |
| Back content | Large number (150-170px range) + one label line + at most one comparison bar | Full UI on the back cannot be read; after the flip there is only one beat of attention. Above 160px, wide strings like "−41%" push past the card edge |
| Ending | Last card settles, true stillness >=40f | R1 |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- Front and back must be a semantic pair (UI to its result). Flipping to unrelated content makes the flip just a fancy image swap.
- When the front is a real screenshot, watch the backface rendering cost; with more than three cards, split them into Sequences.
- Sound candidate: a light "snap" at each card's flip stop frame (sound-design §4.5); three snaps in a row double the rhythm.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/card-flip-reveal/
(CardFlipReveal.tsx)
