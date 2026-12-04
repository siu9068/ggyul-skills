---
id: rhythm/trailer-grammar-moves
name: "Trailer grammar moves"
summary: "One trailer-grammar style. trailer-bumper is an up-front fast-cut hook: three shots fast-cut at 9f each + one silent beat of black, then the opening title."
use: "The opening hook of a trailer (cold open): before the main film, put in the three most eye-catching shots, then a silent beat, then the formal opening."
duration: "A about 4.7s (140f)"
energy: 5
tags: [opening, transition, trailer, cold-open, fast-cut, blackout]
---

## Intent
Each rhythm card in the library covers one area: beat-cut covers cut-point layout, rhythm-interrupt covers interruption. This card covers **the structural moments of a trailer**: not how a given shot moves, but how the joints of the whole film connect. A is the opening hook: 0.9 seconds before the main film, three of the most eye-catching shots fast-cut + one silent beat of black, then the opening. The "preview" in a trailer.

## Style options
| Style | How | When to use |
|----|------|------|
| A trailer-bumper | three shots hard-cut at equal 9f each (0/9/18), each with an internal scale 1 to 1.04 micro push to keep it alive; 27-33f pure black silence; from 33f the title fades in over 16f + 44px out-cubic slight rise (demo title is the video-shotcraft wordmark + brand tagline) | The hook before the main film opens; cold open |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A fast cut | three shots of equal 9f, zero transition; shot 3 focuses on the middle column's Top pages card, enlarged 2.2x as an in-your-face close-up (CSS zoom, text stays sharp) | The beat feel comes from equal lengths; the three compositions must be clearly different |
| A micro push | internal scale 1 to 1.04 linear in each shot | Three stills in a row read as a slideshow; this is the crux |
| A blackout | 27-33f pure black #000 empty div, 6f | Putting anything in the black ruins the "silent beat" |
| close | A still 77f (>=40f) | After the tracking finishes tightening (63f), freeze the whole frame for true stillness |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- The A blackout must be pure black with nothing in it (same family as the drop-blackout ruling). The black is a breath, not another title card.
- A: one hit sound per cut in the triple cut, full silence in the blackout (sound-design §4.5).

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/trailer-grammar-moves/
(TrailerBumper.tsx)
