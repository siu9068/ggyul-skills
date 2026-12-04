---
id: ui-entrance/list-stack-press
name: "List Stack Press"
summary: "List cards fly up from the bottom of the frame one by one and stack; each landing presses the whole stack down and back, and a counter ticks up one step in sync."
use: "Feed, radar, or inbox shots about \"something new every day\"; asset lists where steady accumulation is the point."
duration: "about 3s (18-88f)"
energy: 3
tags: [list, stack, cards, counter, weight]
---

## Intent
"Stacking has weight": as each new card lands, the already settled stack is pressed down and springs back. The viewer reads from that physical feedback that "this was really built up over time." The counter ticking in sync locks in the sense of quantity.

## Motion essentials
- **Anticipation beat (borrowed from Disney principle 2)**: before the first card rises in, give one section-level anticipation beat. The counter lights up 4-6f before the first card, resetting to zero with a slight scale(0.96) to 1, which pulls the eye to the stacking area; then the first card enters. Do this once per section only, not per card.
- Cards rise in from below the frame, with alternating slight tilts that settle flat, stacking one by one on an even beat.
- Each arrival presses the whole stack down 6px and springs back over 8f (the stackPress pulse; this is principle 5 follow-through: the new card's momentum passes into the stack and is absorbed. This one stroke is where the "weight" comes from).
- After landing, finish in drag-hierarchy order (principle 5): the card body stops first, then the stack springs back, then the highlight bar grows (2-4f later). If all three happen on the same frame it reads as a texture swap.
- To close, one glaze sweep passes over the whole stack.
- A screen-space DigitRoll counter rolls one step per landed card; the camera follows the stack downward.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Beat | CUES=[18,30,42,54,66] (12f even spacing), each card flies 22f, bezier(0.45,0.05,0.25,1.12) with end overshoot | A small number of cards (5) can be evenly spaced; only large batch entrances need progressive acceleration (compare deck-deal R2) |
| Entrance | Rises from 600px below, alternating ±2° tilt settling flat, scale 1.06 to 1 | Alternating tilt breaks symmetry; same-direction tilt reads as copy-paste |
| Stack press | When the next card arrives the whole stack presses down 6px and springs back over 8f (pulse [cue,cue+4,cue+8] to [0,6,0]) | This is the stroke that makes it "heavy"; cut it and the stack becomes plain layout |
| Shadow | Two softShadow layers change with height above ground: in the air elevation≈56, settled 3 (closer to the ground while pressed); during flight add vertical motion blur by velocity | Shadow tightens with height, same language as deck-deal/spotlight |
| Linked highlight | 2-4f after landing, on the project-name row (measured from screenshots at card-internal y156-176), grow an accent-color highlighter fill as wide as the project name (amber in the template film), multiply under the text (7f grow + 5f fade); the last card is only ~12f from the cut, so compress to 5f grow + 4f fade | The highlight is a secondary action (principles 5/8): it follows the main action (landing press) and does not compete with it on the same frame; the beat of the final element has to be compressed to the remaining frame budget, not copied from earlier ones |
| Glaze sweep | 360px wide, rotate 14°, mixBlendMode soft-light; after the last card settles, frames 74 to 87 sweep from −500 to 2300, clipped inside each card's rounded corners | Only one sweep in the whole shot, across the whole stack, not per card (Q4) |
| Counter (digit-roll technique) | Continuous odometer position pos: each card landing moves pos +1 step along the digit strip, each step settles in 8f, bezier(0.25,0.8,0.25,1); roll amount = pos·lineH, scrolling continuously down a doubled 0-9 strip | A counter out of sync with landings breaks the illusion immediately; **a single-step roll must be shorter than the card spacing (12f) and the last step must settle before the shot ends**. The approach that remounts and rerolls keyed on count rolls from 0 for 22f each time, so on a 12f beat the previous roll never finishes and the final frame stops at 4 (PR #40 ruling); doubled digit strip + overflow hidden + tabular-nums (without tabular the digits jitter horizontally) |
| Camera | zoom 1.35 to 0.86 on one continuous curve following the stack downward (fed frame by frame to PageCam2D to avoid speed dropping to zero at segment keyframes) | Front-on camera (see Known pitfalls); the camera only follows vertically |

## Sound
Do not give each landing its own long sound; pin click-camera to the counter settling (pinned at f648 in the template film) and transition-soft to the section cut-in (f623). If you do give each card a pop, follow S2's three tricks to avoid a machine-gun effect.

## Known pitfalls
- Stack/list information shots must be front-on (Q6). When the whole film was tilted, this shot was individually rolled back to front-on; verify stylized camera angles shot by shot, do not apply them globally.
- A per-card glint highlight sweep was rejected twice (Q4). A static accent-color fill bar is enough for highlighting; leave the motion to the press-and-spring.
- This shares the same motion vocabulary as history-list-stack (the tail section of the document-typewriter-reveal card). One technique is the lead only once per film (P4); when both are used, one must be demoted to a supporting role.
- The anticipation and drag-hierarchy parameters are borrowed from Disney's 12 principles (the distilled version built into the pixel2motion skill), not from user rulings. They are default suggestions, not orders; when they conflict with a ruling, the ruling wins.
- The anticipation motion must exceed the naked-eye threshold (deck-deal ruling 2026-07-09: at small amplitude the user noticed nothing at all; it only passed after being enlarged 12x). After rendering, self-check: "can you see the wind-up without stepping frame by frame?"

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/list-stack-press/ListStackPress.tsx (originally template/src/aifl/live/ScenePapers.tsx)
