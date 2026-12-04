---
id: typography/pill-slot-cycle
name: "Pill Slot Cycle"
summary: "Word-slot cycling inside a sentence: the fixed sentence stem stays pinned, the pill badge at the end rolls one slot every ~0.7s like a slot machine (the old one flies up, accelerating and fading out; the new one slides in from below with blur), and after N feature words it resolves into a complete sentence."
use: "The cleanest treatment for feature-list copy (faster than a line-by-line list, more meaningful than character-level rolling); a paragraph made of one selling-point sentence plus several verb phrases."
duration: "Entrance 12f + 21f per beat x word count + resolve 14f + hold; about 6.7s for 6 words (demo 200f, including a 48f hold on the full sentence)"
energy: 3
tags: [word-slot, pill, slot-machine, feature-list, sentence]
---

> Energy: a steady metronome with no peak.

## Intent
Listing six features takes six lines as a list, or six beats of one-by-one fades that fill the screen. Word-slot cycling packs them
into **a single slot in one sentence**: the stem "One skill to ___" (the demo is about video-shotcraft: Storyboard it, Capture the page,
Move the camera, Cut on the beat, Design the sound, Render the film) is the promise, and each pill that rolls through
the slot is evidence. At the end the pill flies away and "do it all." lands: the evidence
is listed, the conclusion is stamped. The structure has three acts built in: promise, listing, resolution. The vital point is that the stem
**does not move at all**: the viewer's eyes are fixed on the slot the whole time, and if the stem wobbles the listing effect falls apart.

## Motion essentials
- The stem is absolutely positioned and anchored at its left end. **Do not center it with flex**: the changing pill width would drag
  the stem into reflow (a pitfall hit in the first round, now settled precedent)
- 21f per beat (~0.7s): the swap finishes in the first 8f, then 13f of rest. The rest is for the viewer
  to read the word; a beat that cannot be read is a beat that did not happen
- Entrance: translateY 120 to 0 + blur 14 to 4 to 0, Easing.out(cubic);
  exit: translateY 0 to -130 + blur 0 to 10, Easing.in(cubic), accelerating out.
  The new one decelerates into place and the old one accelerates away; the direction reads as "flipping the page upward"
- An invisible placeholder pill (visibility hidden) in the slot holds the width, and the old and new pills are absolutely positioned
  on top of each other. The slot width changes naturally with the current word without jitter
- Resolve beat: the last pill flies up (7f ease-in), and "do it all." lands from 90px below with
  Easing.back(1.4) overshoot. This is the only overshoot in the film, reserved for the conclusion. After it lands, the whole line glides to center with smooth 26f
  (the stem stays left-anchored during the listing and moves only once the conclusion sentence is complete), and the space between "to do" returns to normal word spacing

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Beat length | 21f/word, 5-7 words | <16f and the phrase cannot be read; >28f and the metronome feel falls apart; 8+ words and viewers start counting |
| Swap window | First 8f of the beat | Stretch it to 12f+ and old and new share the screen too long, reading as two pills fighting |
| Travel distance | In +120 / out -130px | <80px reads as an in-place flash swap; the in/out asymmetry (out slightly farther) makes the exit more decisive |
| Motion blur | In ≤14 / out ≤12px vertical blur, computed from real velocity (0 at rest); in rotateX -38° to 0, out 0 to 34°, flipping around the drum | Without blur the swap reads as a hard pop; >20px and the middle frames smear into blocks of color |
| Resolve overshoot | Easing.back(1.4), 14f | >2 and the conclusion lands like a cartoon; with no overshoot the conclusion has no step up from the listing |
| Closing hold | Full sentence at rest ≥45f | This sentence is the whole point of the segment; without a hold the listing was wasted |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- This card is whole-word pill cycling embedded in a live sentence (not character/digit-level mechanical rolling). Use it only when the copy has a
  "stem + verb phrase" structure; do not force it onto pure numbers or pure title words
- Division of labor with typewriter-moves: the typewriter is "building a sentence one character at a time", this card is
  "the sentence is built, swap a part". They can coexist in one film but do not use both on the same line of copy
- Division of labor with type-rhythm-sync: that card changes properties of existing text with the audio track (content does not change),
  this card changes content. When bound to a track, align this card's beats to the drum hits and do not add weight pulses on top
- Pill phrases should be close in length (the longest in the demo are "Capture the page" / "Design the sound"). A length difference >2x
  makes the slot width jump too hard and the sentence's center of gravity swings left and right
- The resolution sentence and the stem must match exactly in size and weight (both are 96px/800 in the demo).
  If "do it all." is larger than the stem, it reads as a new title instead of the sentence being completed

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/pill-slot-cycle/
(PillSlotCycle.tsx)
Original source: notion-ai 4.5-8.5s
