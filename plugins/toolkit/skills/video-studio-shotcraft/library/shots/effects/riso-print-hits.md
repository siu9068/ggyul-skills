---
id: effects/riso-print-hits
name: Riso print hits
summary: Misregistration impact frame, riso-misregistration-hit single shot. The title slams to a stop, splits into two-color riso plates, shakes twice, and snaps into register.
use: Hit emphasis for a title or card; the paper-and-ink version of a "glitch flash"; a one-off climax used 1-2 times per film.
duration: "4s (120f, single shot)"
energy: 5
tags: [typography, riso, misregistration, impact-hit, print-texture]
---

> Energy: High

## Intent
The RGB chromatic-aberration glitch flash (part of impact-feedback style C) is screen-phosphor language and clashes with a paper-and-ink
tone. This card gives the print substitute: the element splits into two single-color riso plates (demo: fluorescent pink × blue;
a multiply ink feel rather than a screen phosphor feel, and when the two plates register they overlap into dark ink),
like a risograph plate that is out of register, shakes a few times,
and "snaps" into register. Same impact, but the imagined medium is entirely ink on paper. Single shot:
the plates split at the slam stop, oscillate and decay, then hard-cut into register, stamping the hit once. The demo is a video-shotcraft
two-color riso promo poster ("CRAFT IT / LOUD." + three columns of selling points; the center of the round stamp is the single-color lens-engraved mark).

## How to do it
| Style | How | Use |
|----|------|------|
| misregistration-hit single shot | Title slams in and stops over 8f, splits into two plates offset in opposite directions by ~40px, decaying oscillation for 44f, then hard-cut into register + scale pulse + an "ON REGISTER" round stamp comes down | The hit stamp used 1-2 times per film; the landing instant of a title or large type |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Two plates | Two riso inks: fluorescent pink #ff4fa3 + blue #1f5fc4 (register into deep purple). `mix-blend-mode: multiply` layered on recycled paper (#f3eee2 + static paper fibers/ink grain), offset in opposite directions; register = both plates return to zero and coincide | The ghosting that multiply produces is exactly "ink out of register"; screen blending immediately turns into a phosphor glitch; pick complementary hues for the two plates that register into near-black, not pure gray (reads as a shadow) |
| Offset envelope | `offset = A·cos(2πt/18)·exp(-t/60)`, A=(20,8)px, the two plates in opposite directions (300px title); hard-cut to zero at frame 72 | The crux: registering is a **hard-cut jump**, not a gradual settle. Snapping to zero when the decay reaches ~11px residual gives the "snap"; a pure gradual settle does not read as a registration beat |
| Slam in | 8f Easing.in(cubic) from off frame to a stop; the plates split on the hit frame | The split must be on the same frame as the slam stop; 2f late and it reads as two separate events |
| Register pulse | On the zero frame, 4f scale 1.03 to 1; same frame, round stamp scale 1.5 to 1 comes down; on the hit frame the whole page jolts 1.2% and settles back over 10f | The stamping beat; omit it and the registration has no weight |
| Scope | Misregistration applies only to the title; background (sun / plate marks / info bar) stays in register | Splitting the whole frame reads as a glitch rather than print |
| Ending | ≥40f of true stillness after registering | R1 |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not a production-final value;
  on first real use, re-verify against real assets
- **Perceptibility ruling on offset amplitude (this batch, actually rendered)**: the vocabulary list's original ±5px on a 1920-wide frame
  at normal speed is almost invisible to the eye. It only becomes perceptible starting at 16px per plate / 32px total separation (for 200-300px large titles use 20px/40px);
  when unsure about the amplitude, render an extreme version to show the user (perceptibility first)
- This card overlaps semantically with impact-feedback C (negative impact frame). Use this card for paper-and-ink films,
  style C for game/anime films, and do not use both in one film (P4)
- Mixing the offset direction, one horizontal and one vertical (mostly x, a little y), looks more like a misregistered plate; pure horizontal reads as
  side-to-side shaking
- With 300px large type at −0.045em negative tracking, the crossbars of adjacent glyphs can just touch (e.g. the top bars of F to T in CRAFT),
  and the anti-aliasing on both sides stacks into a hairline bright seam. Tighten the preceding letter by another ~0.01em so the two strokes overlap

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/riso-print-hits/
(RisoMisregistrationHit.tsx)
