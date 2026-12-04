---
id: ui-entrance/card-stack
name: "Card stack"
summary: "A set of template cards (9 in the demo) spring in one by one from below the screen, landing faster and faster into a stack; once all have landed, the whole stack fans out in one move, each card rotated 6.5° and shifted 138px by index, and finally the center card is pulled out"
use: "Product sections that need to say \"we have a set of things\"; establishing shots for card walls, template libraries, or plan lists; also works as a build-up beat before a logo"
duration: "About 5.0s (150f@30fps)"
energy: 4
tags: [card-stack, fan-out, spring, stagger, templates]
---

> Energy: the entrance is a string of small bursts, and the spread closes as one smooth group motion.

## Intent
The cards first gather into one object, then spread out into a set of objects. The order matters: whole first, then individuals.
The first thing viewers register is a stack with weight (sense of quantity); only then do they see that each card is different (variety).
The spread is saved for the end and done in one move so it does not fight the entrance beat.

## Motion essentials
(Demo version: a porcelain-white template library launch, the video-shotcraft shot recipe library, 9 shot/template cards at 320×440, native 1920×1080 coordinates)
- Two motion layers stacked separately: the entrance (each card's own spring) and the fan (one spread progress shared by all).
  The final transform is `translate3d(tx, y, tz) rotate(rot)`, composed of the components each layer computes
- Entrance: launch frame `2 + stagger(i, 9, 40, EASE.out)`. The EASE.out mapping makes the gaps large then small (thud, thud, thud-thud-thud, faster and faster).
  Each card uses `springAt(f, start, {damping:13, stiffness:150})`, `y` rises from 820px to 0 (starting outside the frame), and lands in ≈20f.
  In flight it has an alternating ±9° tilt that settles as it lands, plus motion blur by vertical speed (≤10px)
- Weight: as each card lands (passing its target about 6f after launch), the whole stack is pressed down 5px (sin envelope 9f). In the stack each card has a deterministic ±3.2° / ±11px offset,
  like a pile squared up by hand. Before the spread, at 62 to 72f, the stack tightens by 2% (anticipation)
- Fan: `springAt(f, 68, {damping:20, stiffness:95})` is the only spread clock (with one slight overshoot, the inertia of a wrist flick).
  End state `k = i-4`, `rot = k*6.5°`, `tx = k*138px`. `transform-origin: 50% 130%` puts the rotation axis below the card's bottom edge:
  the fan handle is in the hand, and the cards rotate around the wrist
- Stacking order = index (`zIndex = i`, left over right, like a hand of cards spread open) and never changes. In the stack the top card is the last one,
  so there is no top-card jump during the spread
- Camera: during the stack phase a very slow push from 1 to 1.06 gives the stack weight; during the spread (64 to 106f) it pulls back to 0.88 so the full fan is in frame.
  The ground contact shadow widens from 220 to 760 with the fan
- Ending: the center card (solid cobalt cover: the lens mark reversed + "Launch", card name Launch film) slides out 72px along its own axis (overshoot) + 3px cobalt stroke + one light sweep (Q4).
  The title "Start from a shot recipe." (88px) rises word by word, the subline follows, hold 28f

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Card count | N=9 (odd, so the center card owns the middle) | 9 cards × 6.5° = 52° total spread is the comfortable limit; >11 cards need each angle lowered to 4 to 5°, or the end cards fly out of frame |
| Entrance stagger | 40f span, EASE.out distribution | Faster and faster gives the "a string of them" feel; an even distribution reads as roll call, <20f reads as a clump popping up together |
| Entrance travel | y 820 to 0, spring damping 13 | The start must be outside the frame; damping <10 rebounds two or more times, and in a group the wobbles interfere |
| Landing press | 5px, sin 9f | This is where the weight comes from; >10px the stack looks like a trampoline |
| Spread spring | damping 20 / stiffness 95 | One slight overshoot looks like a wrist flick; damping >26 has no overshoot and reads as a mechanical spread, <16 the fan swings back and forth |
| Fan angle | `k*6.5°`, shift `k*138px` | Adjust angle and shift together: more angle without more shift makes the cards cut through each other |
| Depth | `tz = i*2`, perspective 1800px | Only hints at the stacking; depth comes mainly from stacking order + two soft shadow layers |
| Rotation axis | `transform-origin: 50% 130%` | 130% sets how far the "fan handle" is from the card; changing to 50% 50% turns it into a pinwheel scatter |
| Pull-out | 72px overshoot + stroke + light sweep | Only once, only for the center card; pull-out <40px does not read as "selected", >120px the card fights the title |

## Known pitfalls
- The two time windows meet end to end: the last card launches at 42f and lands at ≈62f, anticipation at 62f, spread at 68f.
  Adding cards or a larger stagger lets the entrance eat into the spread, giving a muddy "still flying while already turning". Adding cards means
  pushing the anticipation and spread start later too
- With an even card count, `k` takes half-integers (±0.5, ±1.5…), there is no center card, and the ending "pull out the hero" lands off to one side.
  The demo uses 9. If you switch to a "middle over both sides" zIndex, watch for a top-card jump when going from stack to fan
- Cards are 320×440, centered with `left = CX-CW/2, top = CY-CH/2`, and the fan handle position moves with CH. When resizing, check
  whether the end cards leave the safe margin (at camera 0.88 the outer card corner is about 100px from the frame edge)
- The card faces are handmade template cover placeholders (generated cover image + title + mono metadata); in production replace them with real page slices.
  Covers use only light tints of cobalt / teal / ink, and only the center card is solid cobalt. Keep one "hero" card in real material too
- During the spread (64 to 106f) the camera pulls back to 0.88 to keep the end cards in frame. To cut to the next shot, cut after the pull-out settles (≈120f); do not leave the fan sitting idle too long

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/card-stack/
(CardStack.tsx)
