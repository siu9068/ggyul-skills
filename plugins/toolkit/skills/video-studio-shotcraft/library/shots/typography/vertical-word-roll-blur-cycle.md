---
id: typography/vertical-word-roll-blur-cycle
name: "Vertical Word Roll Blur Cycle"
summary: "The word at the end of the sentence becomes a vertical reel: 3 word changes of 0.55s each (70% outQuint + 30% outBack, fast then very slow with a slight overshoot), neighboring rows get vertical blur and gray by distance, and the center word turns from gray to the accent color the moment it settles."
use: "One-sentence selling points of the form \"Crafted for ___\" / \"Built for ___\", a stem plus a list of audiences or objects; a clean beat in a light-background brand film."
duration: "About 5.0s (150f@30fps: rest, then 3 word changes, then the whole group fades out at the tail)"
energy: 3
tags: [word-slot, reel, vertical-blur, sentence, accent-color]
---

> Energy: three steady beats with no peak.

## Intent
The best way to change the word at the end of a sentence is a reel, not a crossfade: the reel has a **direction** built in (flipping upward),
so the viewer knows "there is another one coming". This card's two identity markers are the **vertical blur** on neighboring rows
(reel depth of field, imitating the defocus of a mechanical drum) and the **tint** on settle (gray to accent color,
"this one is the answer"). The stem (demo `Crafted for`) does not move at all: the eyes are fixed on the reel,
and if the stem wobbles the listing effect falls apart.

## Motion essentials
- The position value `p` is accumulated from 3 windows: `STEPS = [0.16, 0.36, 0.56]`, each window 0.11
  (≈16f, about 0.55s), with 0.09 of rest between windows for the viewer to read the word
- Each window's easing is a **blended curve**: `0.7·E.outQuint(u) + 0.3·E.outBack(u)`.
  outQuint gives the mechanical deceleration of "fast, then very slow", and the 30% outBack gives the slight overshoot and settle-back on landing
- Reel position `translateY(ROW - p·ROW)`, ROW=44px, mask height `ROW·3`=132px
  (three rows visible); the center row is always the mask's second row
- Three distance-driven channels, `d = |i - p|`:
  - blur: `3d` when `d<1`, `3 + 2·min(d-1,1)` when `d≥1` (5px at most); the demo uses SVG
    `feGaussianBlur stdDeviation="0 b"` to blur vertically only, and while turning adds up to ≤4px of vertical motion blur by reel velocity (0 at rest)
  - opacity: `1 - 0.65d` when `d<1`, otherwise `max(0.1, 0.35 - 0.23(d-1))`
  - color: `mixHex(ACCENT_DIM, ACCENT, clamp01(1 - 2.4d))`. **At d>0.42 it is fully
    the dim color**, so it is the accent color only at the exact moment of settling and gray throughout the scroll
- Ending: `seg(t, 0.9, 0.985)` fades out the whole group (stem + reel), leaving no ghost for the next shot

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Word list | 4 words (Launches, Demos, Promos, Every Shot), 3 changes | The last word is the conclusion (the widest word), the first three are examples; >5 words and viewers start counting, <3 words and it does not read as "a list" |
| Beat points | `[0.16, 0.36, 0.56]`, window 0.11 (≈16f) | The 0.09 (≈13f) rest between windows is for reading; a beat that cannot be read is a beat that did not happen; a window >0.18 keeps old and new on screen together too long |
| Easing recipe | `0.7·outQuint + 0.3·outBack` | outQuint is the source of the mechanical deceleration; the 30% outBack gives the "click" on landing; pure outQuint reads as an electronic display sliding |
| Row height/viewport | ROW 44px, mask `44×3`px, word width 190px | Three visible rows are what make it feel like a drum (one visible row reads as a crossfade); the width is hard-coded to 190 so it does not crowd the stem; longer words need it increased to match |
| Neighbor blur | 3px on neighbor rows, 5px at most, **perceived only vertically** | The blur is the "drum depth of field" identity; remove it and it degrades to a sliding word strip; >8px and the neighbor rows smear into gray bars that do not read as text |
| Settle tint | `1 - 2.4d` maps ACCENT_DIM to ACCENT | The 2.4 factor makes the tint happen only at the moment of settling; <1.5 and it colors mid-scroll, losing the sense of "the answer" |
| Type size and weight | Stem and reel both 30px/800, `letter-spacing:-.5px` | Must match exactly: a reel word bigger than the stem reads as two elements, not one sentence |
| Ending fade | `seg(t, 0.9, 0.985)` whole group | About 40f of rest after the last word settles, then fade out; without the hold the listing was wasted |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- **The mask width is hard-coded to 190px**: when you change the word list, the longest word (demo `Every Shot`; phrases with spaces need `white-space: nowrap`) must fit,
  otherwise letters get clipped; conversely, if all the words are short, a large blank area is left on the right and the sentence's weight shifts left. When changing the word list you must
  measure the width again
- Word lengths should not differ too much: the mask width is fixed (this card does not do adaptive width, that is the job of
  pill-chip-slot-cycle-handled), and with a >2x length difference the short words look isolated in the frame
- The stem must be pinned: the demo uses `flex + gap:14px` because the constant mask width never pushes
  the stem. Once you switch to an adaptive-width reel, you must switch to absolute positioning anchored at the left end,
  otherwise the stem swings left and right with the word width
- `p` is **accumulated** from three windows, so the windows must not overlap: overlap lets p jump
  a whole row within one frame, and the reel "skips a slot"
- Division of labor with pill-chip-slot-cycle-handled: that card is a dark capsule + adaptive width that pushes words apart
  (the word is a badge), this card is a bare-word reel (the word is part of the sentence). Keep only one per film
- Sound: each settle is a rhythm point; pair it with a light mechanical/toggle sound. For three in a row alternate two samples
  to avoid a machine-gun feel; see sound-design.md for the rules

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/vertical-word-roll-blur-cycle/
(VerticalWordRollBlurCycle.tsx)
