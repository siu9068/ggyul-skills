---
id: ui-entrance/research-card-stack-scroll
name: "Research Card Stack Scroll"
summary: "Dark paper cards fly in along a lower-right axis to stack at the center, one every 12 frames, with a 1-frame squash on landing; only the top card renders title, authors, and abstract sharply, the cards below blur and darken more with stack depth and show only a title bar, and a horizontal background grid moves down in sync as a speed reference."
use: "Conveying scale like \"read a huge amount of material / processed a mass of documents\"; capability shots for research, search, or batch-processing products."
duration: "about 4.8s (144f@30fps)"
energy: 4
tags: [cards, stack, documents, throughput, depth-blur]
---

> Energy: steady and high-frequency; no burst, but constant pressure.

## Intent
The message is "quantity," but showing 13 cards at once reads as a wall. Make it a pipeline instead: cards come in one at a time, each one is read (the top card is always the fully rendered one), and once read it sinks into the stack and blurs. The viewer feels continuous throughput, not a static pile. The background grid moving down at the same speed is the speed reference. Without it, the stacking reads as "cards shrinking in place."

## Motion essentials
- The timeline uses real frame numbers, not normalized t: internal `F=144`, and each card's local time is `e = t*144 - i*12`. All choreography (entrance, stacking, depth) is hard-coded with `PER=12` frames as the beat unit.
- The entrance is a short 6-frame move: `seg(clamp((e+6)/6), 0, 1, E.outCubic)`. Note that it starts at `e=-6`, so the card starts flying 6 frames before its own beat arrives, with `translateY(-40→0)` + `scale(0.94→1)`.
- Landing squash: for `e ∈ [0, 1.6)` the y scale is additionally multiplied by 0.97, for only 1.6 frames. It is too short to read as deformation and only reads as "landed solidly."
- Stack drift: after landing, `drift = e/12*30`, moving 30px down and `XOFF=9`px right per beat, forming an axis that leans slightly to the lower right. Because of this axis, the 13 cards are not stacked concentrically but form a pile with thickness.
- Depth falloff: `depth = min(1, drift/(30*3))` reaches the bottom within three beats, applying `blur(depth*4)` + `brightness(1-depth*0.25)`. Further down, `(drift-30*3.2)/(30*1.6)` pulls opacity to 0 to recycle the card.
- Single focus: `focus = floor(f/12)`. Only the card with `i === focus` shows its body (author line + 4 abstract skeleton lines); every other card's body is set straight to `opacity:0`, leaving only the title. There is always exactly one "card being read."
- Background grid: `translateY((f/12*30*S) % 24)`. The offset is derived from the same `GAP=30` as the cards' drift, so the grid and the stack move at exactly the same speed; modulo 24px makes it loop seamlessly.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Beat | PER=12 frames per card, 13 cards | 12f is the floor for "tight but readable"; <8f the title cannot be read, >20f the sense of scale collapses into a card-by-card display |
| Entrance travel | 6 frames (outCubic), lead of -6 frames | Travel is only half a beat, so each card has landed before the next arrives; with travel ≥ PER two cards are in flight at once |
| Entrance offset / scale | `translateY(-40→0)`, `scale 0.94→1` | 40px against a 96px card height is small: the card "drops in," it does not "fly in"; the scale difference is only 0.06, any larger and it reads as a popup |
| Landing squash | 1.6 frames, y axis ×0.97 | 3% is just perceptible; >6% or longer than 3f shows rubbery deformation |
| Stack axis | Per beat y+30px, x+9px | The 9/30 ratio sets the axis slope; with x at zero it becomes a concentric pile straight down and the sense of thickness is gone |
| Depth falloff | `depth = drift/90`, blur 0 to 4px, brightness 1 to 0.75 | Falloff completes within 90px (3 beats), so only about 3 cards are ever "half sharp" on screen; lengthening the falloff makes the blurred pile below too thick and the frame gets dirty |
| Recycle window | Fade starts at `drift > 96px`, reaches 0 within 48px | Recycling too early shows cards vanishing mid-frame; too late and all 13 are on stage, raising DOM and blur cost |
| Content coordinate system | Logical 420×250, whole thing `scale(min(W/420, H/250))` | All pixel values are written in the logical system, so changing canvas size needs no re-layout; card 296×96 and font size 9.5px are logical values |

## Known pitfalls
- Card count and beat are bound: `13 cards × 12 frames = 156 frames > F=144`, so the last two cards are still entering at t=1 and the last frame is not a clean still. For a freeze ending, keep the card count within `F/PER - 1` (≤11 cards at a 12-frame beat).
- `focus = floor(f/12)` can exceed the card count (at f=144 focus=12, which happens to be the last card). After adding cards or changing the beat, make sure focus does not point at a nonexistent index for long, or you get "no card is sharp."
- All time constants are hard-coded on the 144-frame assumption (`F=144`, `fr=f/F`). Changing the duration requires changing F too, or the beat stretches with the duration and the tight 12-frame feel is lost.
- The titles are 13 realistic placeholder paper titles, and the `preprint:24xx` numbers are generated from the index; in production replace them with the project's real document titles. The abstract skeleton line widths from `rand(i*5+k)` are deterministic pseudo-random; do not swap in Math.random.
- Dark cards (`INK` fill + `#2A2A2A` stroke) on a `#FAFAFA` light background are the precondition for this contrast. If the cards become light, the `brightness(0.75)` depth falloff is barely visible; switch to opacity or grayscale falloff.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/research-card-stack-scroll/
(ResearchCardStackScroll.tsx)
