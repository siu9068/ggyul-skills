---
id: ui-entrance/doc-park-left-pill-deal
name: "Doc park left, pill deal"
summary: "The document slides left instead of fading out, leaving about 35% of its width visible and shrinking slightly to 0.92; on the right, three white outlined pills are dealt slowly to the narration's rhythm (outBack pop-in), the caption under each pill darkens word by word after it lands and fades out before the next arrives, and the document on the left keeps auto-scrolling very slowly to stay \"being read\""
use: "Narration-driven sections that give findings one at a time; core explainer shots for document understanding, recommendation reasons, or review comments"
duration: "About 5.8s (174f@30fps)"
energy: 1
tags: [document, pills, narration, stagger, caption, park]
---

> Energy: a slow deal rhythm with no peak in the whole clip; the auto-scroll keeps it alive.

## Intent
Findings need to come one at a time for viewers to remember them. But if the source document fades out, the findings float with no foundation: viewers
do not know where these statements came from. This card's answer is **to keep the source on screen**: the document parks on the left showing only a strip, still
scrolling slowly (to show it is being read), and each finding on the right grows out of that document. The deal rhythm is deliberately slow
to give the narration time to finish a sentence.

## Motion essentials
- Parking is not fading out: `seg(t, 0.06, 0.24, E.inOutCubic)` drives
  `translateX(0→-55%) scale(1→0.92)`, and `transform-origin: 0% 50%` anchors the scale at the left edge,
  so the document does not leave the left side of the frame as it shrinks. In the end about 35% of its width shows
- Constant auto-scroll: `translateY(-t * 120)` is continuous and uniform (≈0.7px/f), and the content is at least 140px taller than the container.
  The old modulo version `-(t*3 % 1) * 40` made non-periodic content jump back a full 40px every 1/3 of the clip, visibly, and has been dropped
- Slow deal: the three pill start points are hardcoded as `T0 = [0.26, 0.48, 0.70]`, interval 0.22 (about 38f / 1.27s).
  That is the length of one short narration line, not a regular UI stagger
- Each pill runs two curves in parallel: `o = seg(t, f, f+0.035, E.outQuad)` drives opacity (fast, about 6f),
  `b = seg(t, f, f+0.062, E.outBack)` drives `translateY(14→0) scale(0.94→1)` (slow, about 11f
  with overshoot). Seen first, settled second: it feels more like being "caught" than a single curve does
- Caption in four stages: start `cs = f+0.05` (about 3 frames after the pill lands), `show` appears quickly over a 0.02 window,
  `inn` darkens word by word spread over `(ce-cs)*0.7`, `ce` is the next pill's start minus 0.03 (last pill ce=0.98),
  and `out` fades over `ce-0.05→ce`. Each caption has cleared before the next pill enters, so the frame always has only one line
- The pills end as a static list (`top = 54 + k*48`); once all three land they stay on screen, reading as
  "the findings list is complete"
- Evidence link: after each pill lands, the matching evidence sentence in the document is highlighted left to right with a marker (f+0.06→0.13),
  and a thin accent line connects from the end of that sentence to the pill's left edge (f+0.04→0.11 draw-on), fading out with that caption

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Deal starts | `T0 = [0.26, 0.48, 0.70]`, interval 0.22 (≈38f) | The interval is the narration line length; below 0.12 the caption's word-by-word darkening cannot finish and reads as a caption that flashes and is gone |
| Park window | 0.06→0.24 (inOutCubic) | Must finish before the first pill (0.26); overlap gives a muddy "document still sliding while pills are already dealing" |
| Park amount | `translateX -55%` + `scale 0.92`, about 35% visible | Too little visible (<25%) and the document becomes decoration and loses its "source" meaning; too much and the right side has no room for the 172px-wide pills |
| Pill opacity window | 0.035 (≈6f, outQuad) | Shorter than the motion window on purpose: solid first, steady second; equal windows read as an ordinary fade-in |
| Pill motion window | 0.062 (≈11f, outBack), y 14→0, scale 0.94→1 | The outBack overshoot is the feel of "a card dealt onto the table"; switching to outCubic makes it a flat float-up |
| Caption delay | `cs = f + 0.05` (≈9f) | The caption only starts after the pill lands (0.062); earlier, the caption appears before the finding |
| Caption darkening span | `(ce-cs)*0.7` | 70% of the line's visible time; the last 30% is fully solid rest time for reading. At 1.0 the caption fades out just as it finishes being read |
| Auto-scroll | `-t × 120px` continuous, uniform | About 0.7px/f over 5.8s, a hint-level "being read" speed; >3px/f it grabs attention and becomes a scroll showcase |

## Known pitfalls
- The auto-scroll is a continuous offset, not a modulo loop (modulo only avoids jumps when the content itself is strictly periodic). When changing the duration or
  travel, make sure the document content is taller than the container by at least the full travel, or the end scrolls into blank space
- The last caption's `ce = 0.98` means it fades out over 0.93→0.98, and the last frame has only the three pills with no caption. To keep
  the last line until the end, set the last `ce` to >1 and remove out
- Pill position is hardcoded as `left:214px, top:54+k*48`, width 172px, a set of numbers matched to a 480-wide canvas and the parked document
  (about 87px visible). Changing the park amount means changing PX too, or the two overlap
- The three pill texts (in the demo, the three shot cards recommended by a video-shotcraft promo brief: Crash Zoom / Deck Deal / Logo Sting) and the three captions are illustrative, and caption
  length directly affects how fast the word-by-word darkening reads. After swapping in real text, retune the `inn` span for the new line length
- The pill count is hardcoded to 3 (the length of `T0`). At 4 there is not enough time: the last start goes past 0.9 and the caption cannot
  finish. For 4 or more, shorten each line instead of forcing them in
- The caption's `ce` depends on `T0[k+1]`, so changing any pill's start also changes the previous caption's visible time. This
  coupling is intentional (a caption always fills the time until the next pill), but be aware it is not an independent parameter when tuning

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/doc-park-left-pill-deal/
(DocParkLeftPillDeal.tsx)
