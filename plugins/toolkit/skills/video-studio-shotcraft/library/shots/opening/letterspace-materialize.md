---
id: opening/letterspace-materialize
name: Letterspace materialize
summary: A widely letterspaced wordmark crystallizes as every character draws in parallel and continuously; all letters start on the same frame, strokes grow like handwriting, and they finish together on the same frame into a word. A brand wordmark developing over an atmospheric background.
use: Brand wordmark entrance at the end or start of a film (thin skeleton wordmark with wide letterspacing; the demo is video-shotcraft in all lowercase); chapter title lettering; a closing frame that needs a quiet, premium feel.
duration: "rest ~15f + draw ~50f + final rest >=30f; whole segment 3-4s"
energy: 1
tags: [typography, outro]
---

## Intent
The wordmark neither fades in nor types on; it "crystallizes". The strokes of all letters start growing continuously at the same time, as if one invisible hand were writing every letter at once, and they all finish into the word at the same instant. Two critical points:
**Continuous**: the strokes must be a process drawn continuously, with no mask segmentation. Drawing half and then the other half gets seen through; any in-between frame should look "half written".
**Synchronized**: every letter starts on the same frame and finishes on the same frame. Per-letter stagger means typewriter; here the meaning is the ceremony of the whole word as one.

## Motion essentials
- Each character uses a skeleton-stroke SVG path (single-line glyph), with normalized pathLength + strokeDashoffset drawing continuously from 1 to 0.
- All characters share one progress p: they start on the same frame, and normalized pathLength makes letters with different stroke lengths finish on the same frame (no per-char delay/jitter).
- Glyph proportions: squarish and slightly wide (glyph aspect ratio ≈1.07; measured ruling: tall narrow glyphs were rejected as "too tall"). Thin strokes + wide letterspacing (letterSpacing ≈0.6em). The demo wordmark is video-shotcraft (brand guidelines require all lowercase): a geometric lowercase monoline face with perfectly round bowls. In a 64-high viewbox, baseline 59 / x-height 22 / ascender 5; scaled up x1.3 overall with strokes counter-scaled to stay at 5.5px.
- Draw curve: ease-in-out overall, slightly faster in the middle and slightly slower at the ends (the feel of starting and lifting the pen).
- Background: an atmospheric gradient or a live-action empty shot (dusk mountain landscape type). The wordmark is the only motion in the frame.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Draw duration | ~50f (starts f16, ends f68 @30fps) | <30f and the "drawing" process cannot be read; >80f drags |
| Synchronization | All characters start and end on the same frame, zero stagger | Ruling: a per-letter staggered version was rejected with "all letters finish writing at the same time" |
| Continuity | pathLength grows continuously, no segment jumps | Ruling: a mask-segmented version was rejected with "it should be strokes drawn continuously" |
| Glyphs | Skeleton monoline, glyph aspect ratio ~1.07, thin strokes | Tall and narrow (ratio <0.8) was rejected; thick strokes lose the crystallizing feel |
| Letterspacing | ~0.6em | Wide letterspacing is this card's identity; below 0.3em use a regular draw card instead |
| Final rest | >=30f | After crystallizing, the viewer must get to read the whole word once |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not a production-final setting. Verify against real footage on first real use.
- Split with draw-svg-trace: that card is general drawing (icons, illustrations, single elements). This card's critical point is the whole-word crystallizing ceremony with **all characters in sync**, and it is limited to brand wordmark contexts.
- Split with type-assembly-moves: that card assembles letter blocks (moving pieces together). In this card strokes grow from nothing and characters do not move.
- Skeleton glyphs need hand-drawn paths (off-the-shelf font outlines are double-line contours, and drawing them looks different). The demo's 13 lowercase glyphs (v i d e o - s h t c r a f) each carry their own width w; in real use, reuse the glyph library in the demo first. Letters with several sub-strokes (the dot on i, the crossbars on t/f) put those at the end of the path in drawing order, and with normalized pathLength they still finish on the same frame.
- The source (superhuman-promo) background is a live-action dusk mountain scene with reflections on water. The demo approximates it with a gradient; in real use, prefer a live-action or AI-generated empty shot.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/letterspace-materialize/
(LetterspaceMaterialize.tsx)
Source footage: superhuman-promo.mp4 ≈4.5-6.5s
