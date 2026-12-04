---
id: effects/scanline-annotate-focus
name: Scanline annotate focus
summary: A scan line sweeps down an existing page at constant speed; each block whose bottom edge it crosses is caught by a four-corner viewfinder that springs in from an outset (one overshoot), then gets a machine label typed out letter by letter, while a status line at the top counts 00/06 to 06/06.
use: Analysis shots of "AI is reading your page/brand"; breakdown intros of a design system or brand guidelines; self-explaining sections about product capabilities.
duration: "about 5s (150f@30fps)"
energy: 3
tags: [effects, scan-line, annotation, viewfinder-brackets, analysis]
---

> Energy: Medium (mechanical and calm; the scan line drives the rhythm at constant speed and the annotations are the beats)

## Intent
Turn the abstract act of "analysis" into a visible chain of cause and effect: wherever the scan line goes, that block gets framed and
named. The viewer is reading "the machine's line of sight", so the scan line must move at constant speed and the annotations must lag strictly behind
the scan line's passage: **scan first, then snap the frame**. Once the order slips, it becomes a pre-choreographed animation.

## Motion essentials
- The two color sets have a strict division of labor: the **brand color** (terracotta `#C4552D` in the demo) appears only in the page content, the **machine color** (cobalt `#2B4FD8`)
  is only for the scan line / corner marks / labels / status line, so the viewer can tell "the page itself" from "the machine's line of sight" at a glance
- The page (in the demo, the video-shotcraft website: lens-engraved mark + wordmark, H1, sample-film cover, CTA, color swatches) sits in a 1560×840 browser window (two soft shadow layers), with the status line above the window outside it; a very slow push from 1.000 to 1.035 over the whole shot
- Scan line runs 6 to 80f at **strictly constant speed** across window y −20 to 860: 3px light core + a 140px fading pale-blue wash behind it and an 18px dot-grid afterglow;
  a triangular cursor on each side of the window frame slides with the line, and the left one reads out the current `Y 0412`
- Trigger frames are derived back from the bbox: `ft = frameAtY(y + h)` (the frame where the scan line crosses the bbox **bottom edge**), sorted by bottom edge, then clamped
  to a minimum gap of 4f; demo measured LOGO 19f, NAV 23f, H1 48f, CTA 68f, HERO 72f, PALETTE 77f
- Viewfinder: four L corners (3.5px round caps) close in from a 76px outset to the bbox with `spring(damping 15, stiffness 210)`
  (one visible overshoot, slightly inside the bbox and back); arm length 40 to 26px tightens one step 3f later (follow-through); `ft+3→+6` a cobalt focus flash inside the frame
  (fill 0.075 + 2px inner stroke), `+6→+18` fades
- Label appears at `ft+5`: a design-tool-style small tag, white text on cobalt (height 50, 32px monospace, category 750 bright / detail 500 at 78% white),
  text typed out at ~2.2 characters/frame, tag width grows with the text (right edge slightly leading) + white block cursor, rises 8px to 0
- The status line counts triggered blocks live `SIGNALS 0n / 06` + a scan progress bar; 8f after the last block fires it switches to `BRAND READ` (in machine color),
  and the ~60f hold after that is a complete poster

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Scan line | 74f constant speed, window y −20 to 860 | **Zero easing**: add ease and it reads as "someone dragging a progress bar"; under 60f the labels cannot finish typing and pile up |
| Trigger conversion | ft = SCAN0 + (y+h−Y0)/(Y1−Y0)·(SCAN1−SCAN0) | To change the scan window, change only the four constants SCAN0/SCAN1/Y0/Y1, and triggers follow automatically |
| Minimum gap | prev + 4f | LOGO / NAV on the same row would pop on the same frame; only after clamping can they be read one by one |
| Viewfinder close-in | outset 76px to 0, spring damping 15 | Outset by pixels rather than scaling by ratio, so large and small targets close in by the same amount; an outset <40px does not show an "aiming" motion |
| Corner marks | arm length 40 to 26px, stroke 3.5px | An arm longer than 1/3 of the target's short side becomes a full border and loses the "viewfinder" meaning |
| Focus flash | peak fill 0.075 | Above 0.12 it becomes a gray box on a light background, reading as "selection highlight" rather than focus confirmation |
| Label | from ft+5, ~2.2 characters/frame, 32px monospace | The 5f lag is the causality of "name it once the frame is steady"; drawing the tag at full width first and then typing exposes an empty blue bar |
| Counter line | counted live from fired, 30px monospace | A counter hard-coded to the timeline goes out of sync as soon as a bbox changes; it must count live |

## Known pitfalls
- **Scan-line trigger timing is tightly bound to the target bboxes**: after changing page content, the targets' `x/y/w/h` must be re-measured;
  bboxes are measured by hand (not measured automatically from elements), with about 12-16px of margin
- Label placement is one of four (`right / above / below / belowRight`), width estimated from monospace character count `CHAR_W = 0.6em`;
  when a word gets longer, first check whether it overlaps a neighboring module or pushes out of the window. Put labels for wide targets like H1 above; for targets in the upper right, right-align the label below
- On a light page, the scan line and corner marks need a dark, saturated machine color; a pale glowing line is nearly invisible on a light background
- Division of labor with `scanline-assemble-flyin`: that card is "scanned means assembled" (the page goes from empty to full),
  this card is "scanned means annotated" (the page already exists, only analysis happens)

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/scanline-annotate-focus/
(ScanlineAnnotateFocus.tsx)
