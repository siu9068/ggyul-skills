---
id: typography/typewriter-moves
name: "Typewriter Moves (Error Retype)"
summary: "Typewriter error-retype: a three-act \"change of mind\" play of deleting and retyping: type a bland word, hesitate, backspace it away, then type the selling-point words faster."
use: "Slogan or selling-point cards, negation-style copy; text entrances that carry their own sense of time."
duration: "~5.3s (160f)"
energy: 2
tags: [opening, typewriter, retype, slogan, cursor]
---

## Intent
Typing is the only text entrance that carries its own sense of time: letters arriving one by one is rhythm in itself,
with no extra animation needed. Variant A treats typing as a **monologue**: type a bland phrase letter by letter
(in the demo, "just a slideshow" under the eyebrow Introducing video-shotcraft), pause and hesitate,
backspace it away, then type the selling-point phrase faster ("your cinematic crew"). A three-act play of hesitation, negation, declaration;
the whole drama lives in the difference between the three speeds.

## Variant
| Variant | How | Use |
|----|------|------|
| A error-retype | Type 2f per character, pause 16f with the cursor blinking twice, delete 1.5f per character, retype 1.5f per character with no hesitation; the cursor stays solid while typing and deleting and blinks only during the pause | The "change of mind" play on slogan cards; negation-style copy |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Character rhythm | substring(0, floor((f-start)/step)), frame-deterministic, no interpolation | Any eased typing reads as a loading animation |
| Three speeds | Type 2f per character, delete 1.5f, retype 1.5f with zero hesitation | The difference between the three speeds must be perceptible; an even-speed change of mind reads as a bug, not drama. This is the vital point |
| Three cursor states | Solid while typing and deleting = decisive; blinking twice at a 4f half-period during the pause = hesitation; blinks twice after the final text, then removed | The cursor is the actor's face; blinking at a constant rate the whole time removes the "hesitation" |
| Layout | Fixed-width span per character (60px monospace slot), anchored at the left edge | Variable-width fonts or measuring the whole string reflow and jitter frame by frame |
| Ending | Still ≥50f | Even a cursor remnant at 0.05 opacity ruins true stillness |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- Strongly sound-dependent: key clicks aligned per character, backspace pitched lower (sound-design
  §4.5). A silent typewriter is just a caption generator
- ≤1 per film: the change of mind is a one-time dramatic turn; changing your mind twice is a stutter
- You must have either a monospace font or per-character spans, otherwise the whole line reflows
  as each character arrives and the typing becomes twitching

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/typewriter-moves/
(TypewriterErrorRetype.tsx)
