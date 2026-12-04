---
id: typography/type-assembly-moves
name: "Type Assembly Moves"
summary: "Three ways to assemble text: split-text-stagger rises letter by letter, letterform-drift-assembly drifts and gathers, text-on-path flows in along a line."
use: "Entrances for big titles or taglines; belongs to the same title-entrance family as type-entrance-moves and document-typewriter-reveal, use at most 2 kinds per film."
duration: "4-5.5s per variant (action segment A ~56f / B ~104f / C ~110f; demo full length with hold: A 130f / B 150f / C 160f, each exports `*_DURATION`)"
energy: 4
tags: [title-entrance, letter-stagger, drift, text-on-path, assembly]
---

> Energy: A medium / B medium-high / C medium.

## Intent
The title-entrance library already has an "in-place transform family" (letter drop/typewriter: letters change form in place). This card adds the "assembly family": letters **gather from elsewhere into** the title, and the motion path
itself is the show. A is piano-key style: each letter slides up from below an invisible crop line; rational and crisp, the most
general-purpose. B is title-sequence style: letters scatter, drift in with blur, and lock and darken one by one, with the ceremony of Stranger Things;
suited to revealing a brand name. C is semantic: letters stream in single file along a rising curve
and then straighten up. The curve can trace a chart's growth line exactly, so the text and the data tell the story in the same frame.

## Choosing a variant
| Variant | How | Use |
|----|------|------|
| A split-text-stagger rise | Each letter in an overflow box does translateY(115% to 0) with 10% overshoot, delay i x 2f, baseline grows in sync (demo: light scene, 136px brand line "FRAME MOTION.") | General default; crisp and rational |
| B drift-assembly drift and gather | Letters drift in from seed directions ±260-360px + blur 8px + rotation ±24° + depth 1.22, staggered into place, with a darkening pulse on the lock frame; once assembled the whole word breathes to 1.04 (demo: light scene, 148px brand name "Shotcraft") | Brand-name or title-sequence-level reveals |
| C text-on-path flow along a line | The whole string advances rigidly along arc length by real advance widths (last letter leads, rotated to the tangent angle, readable while moving); on arrival each letter lifts along an arc to the top-left title position (demo: midnight dark scene, revenue growth line + value tag) | When the curve has meaning (growth line/process line) |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A overshoot | 10% (14f out-cubic rise to −10%, then 6f settle back; the original 6% was measurable but not perceptible, increased after real renders) | The settle-back must be visible at normal speed; the fast part of the rise adds y-direction blur by vertical velocity |
| B lock pulse | Letter color darkens to #000 + stroke 0 to 3px to 0 / 8f | On a white background use darkening + stroke, not glow (precedent) |
| B drift binding | Displacement (1−p), rotation, depth scale, blur 8(1−p), opacity 0.35 to 1 all share one p (Easing.out(cubic), 45f per letter, 3f stagger) | On separate curves, letters "arrive but are still blurry" |
| C straighten | Stop 8f on arrival, then left to right with a 1.1f stagger, 18f lift: y uses a fast curve with ~4% overshoot, x uses in-out, rotation settles 2f later, so the path is an arc; the final positions are laid out by measured glyph widths | Without straightening it stays "hanging on the line" forever and does not read as a title; with a long lift, overshoot >5% pushes into the eyebrow |
| C curve | evolve (dashoffset proportional to arc length) grows in sync with the lead letter; in the demo it is a chart growth line (electric blue 5px stroke + outer glow + gradient area under the line + cyan lead dot with a pulse at the top + grid ticks + quarter markers) | If the curve finishes drawing before the text travels, it reads as two animations |
| Ending | Everything settled and truly still ≥30f | R1 |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- The title-entrance family now has five variants (the three in this card + type-entrance-moves + document-typewriter-reveal);
  the hard rule of **≤2 kinds per film** (P4) still holds
- Variants B and C are both high-attention entrances; do not stack camera moves on them. The camera must stay steady while the letters fly
- In variant C, do not let letters start running individually: later letters would overtake earlier ones and the low part of the curve inevitably bunches up (the original version hit this);
  advancing rigidly along arc length with letter spacing from real advance widths is what makes the whole sentence readable. At type sizes >80px letters bite into each other at the curve's bends;
  for large type use a gentler curve or fewer letters

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/type-assembly-moves/
(LetterformDriftAssembly.tsx / SplitTextStagger.tsx / TextOnPath.tsx)
