---
id: typography/type-entrance-moves
name: "Type Entrance Moves (Letter Drop Physics)"
summary: "One title text entrance: letter-drop-physics, where letters fall (slammed down by gravity, bounce, stand crooked, and on the last beat all straighten up together)."
use: "Entrances for big titles or chapter cards; same family as type-assembly-moves (assembly) and document-typewriter-reveal (typewriter), choose one, they are mutually exclusive."
duration: "5s per variant (including hold and still ending; action segment ~116f, demo 150f)"
energy: 4
tags: [title-entrance, letter-drop, physics, bounce, playful]
---

> Energy: physical fun.

## Intent
The title-entrance library already has the typewriter (calm document feel) and the assembly family (letters gather from elsewhere). This card adds
physical comedy: letters fall from the sky, slam the ground and bounce, stand crooked, and on the last beat
all straighten up together. Good for breaking the ice in an opener with a light tone (the demo slams the brand name "Shotcraft" down until it stands,
and the subtitle "Every shot lands on the beat." floats up on the straightening beat). Title entrances: ≤2 kinds per film (P4).

## How
| Variant | How | Use |
|----|------|------|
| A letter-drop-physics letter drop | Letters slam down from the top in a stagger, with gravity acceleration + two decaying bounces + crooked standing on landing; on the last beat they all straighten up together | Openers with a light tone; ice-breaking titles that feel "alive" |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Drop | Letter i launches at frame 4+36·(1−(1−i/(n−1))^1.5) (first and last letters fixed at 4f / 40f, intervals get denser; demo 9 letters, 6.5 to 1.6f); y = −DROP + DROP·(t/24)² (gravity), then 4u(1−u) parabolic bounce 30%, then second bounce 9% | A bounce decay of 30%/9% is the sweet spot of "springy but not noisy"; three or more bounces read as jelly |
| Tilt | At the moment of landing, rotate to seed hash ±6° and hold | The tilt is half of the "physical feel"; all letters landing straight reads as an ordinary slide-in |
| Straighten beat | After everyone settles (e.g. frame 110), 6f ease-out, all rotate to 0 + scale 1.06 to 1 together | Straightening together is the period at the end; staggered straightening breaks up the ceremony of "standing at attention" |
| Ending | Truly still ≥20f after the action | R1: all properties locked during the still period (including after the tilt returns to zero) |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- The landing slam is a candidate for strong sound dependence (sound-design §4.5): pinning a sound to each letter's frame doubles the sense of weight;
  the silent version works too but has half the punch
- Letters do not really collide with each other (the demo uses independent paths per letter); spacing them out is enough.
  If you want "knocking each other crooked" you need pre-baked trajectories, which costs a lot for little gain
- Choose words without descender letters (g/j/p/q/y) or calibrate the ground per glyph: the demo sits on the baseline,
  so descenders would "stick into" the ground
- A title entrance draws high attention on its own; do not let other high-energy entrances compete in the same frame

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/type-entrance-moves/
(LetterDropPhysics.tsx)
