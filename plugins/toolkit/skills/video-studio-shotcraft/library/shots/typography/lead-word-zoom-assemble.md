---
id: typography/lead-word-zoom-assemble
name: "Lead Word Zoom Assemble"
summary: "The first word fills the center of frame at 2.3x font size and keeps pushing in 6% during its hold, then one curve does both \"shrink to final size\" and \"slide the whole line left into place\" while each following word is pushed in from 0.5em right of its slot; the pivot is pinned horizontally to the first word's center and vertically to the baseline (measured on mount), a subline rises in the same window as the line moves up, and after a pause the whole scene crash-zooms in and defocuses to hand off."
use: "Introducing cards for a brand or product name; the second shot of a launch-event opener; a one-sentence claim that needs \"one word fills the frame first, then the full sentence completes\"."
duration: "about 2.8s (84f@30fps; sentence assembled by f36, move-up and subline f32-46, still 26f, crash in the last 12f)"
energy: 4
tags: [title, introducing, zoom, assemble, opening, brand-name]
---

> Energy: it opens with a frame-filling large word, but there is only one motion throughout, no second hit.

## Intent
The easiest mistake on a title card is "the whole sentence fades in together": viewers receive 5 words at once and remember none of them. This card turns
reading order into **physical order**: first give only one word, so large it fills the frame and still pushing toward the viewer, so viewers
are forced to read it first; then that word retreats to its size and position within the sentence, and the sentence grows around it. By the time it lands, viewers
have read the main word twice.

The real critical point for the feel is the **pivot**, more than the scale curve. The first word travels from "dead center of frame" to "the position of the third character
in the line". If the pivot is the line box center, the scale and the left slide each pull the text in different directions, and the baseline visibly jitters in the last few frames.
Pin `transform-origin` horizontally to the first word's center and vertically to the baseline. Those two points never move, and the whole line just
"shrinks" with no drift at all.

## Motion essentials
- **Two scale phases summed into one scale**:
  `scale = interpolate(f, [0,12], [2.3, 2.3·1.06], PUSH_EASE)
         + interpolate(f, [12,24], [0, 1-2.3·1.06], ZOOM_EASE)`.
  The first phase is the push-in during the hold (`cubic-bezier(.25,1,.5,1)`, decelerating and hanging at the peak), the second is the shrink
  (decreasing from the peak all the way to final size 1). Written as a sum instead of a phase check, there is no velocity break between the two
- **Shrink and left slide share ZOOM_EASE** (`cubic-bezier(.5,0,.05,1)`, heavy ease-in-out, zero bounce):
  `translate = interpolate(f, [12,36], [slideDistance, 0], ZOOM_EASE)`. The two actions must read as
  **one** motion; on separate curves they read as two beats, "shrink first, then slide away"
- **Where the offset comes from**: `slideDistance = lineWidth · (0.5 - leadRatio)`, where `leadRatio` =
  the first word's center as a fraction of the line. For the first word to sit at dead center, the whole line has to start offset right by that much
- **Measure the pivot**: on mount `delayRender` suspends rendering and measures three values: the line's `offsetWidth`,
  the first word's `offsetLeft + offsetWidth/2`, and the baseline. The baseline is read with a **zero-size inline-block ruler**
  (the `offsetTop` of `<span style={{display:'inline-block',width:0,height:0}}>` is the baseline),
  much more accurate than an estimate like `lineHeight × 0.8`. Once measured, call `continueRender`, and write `transform-origin`
  as `${leadRatio*100}% ${baseline}px`
- **Following words are pushed in, not faded in**: word i (i≥1) starts at
  `pushStart = 12 + 6 + (i-1)·4`, with `translate` from `0.5em to 0`
  (`cubic-bezier(.22,.8,.36,1)`, fast start, long landing), and opacity finishes its fade in only 2f. The fade must be very short,
  or the word "emerges" instead of "being pushed into its slot"
- **The space between words must sit outside the inline-block**. Trailing inside the word span it gets clipped by the line box,
  and after landing all the words stick together (a bug in the upstream original component, fixed here)
- **Three-beat close at the scene layer**: f32-46 the whole line `translateY 0 to −56px` (outCubic), and the subline fades in + moves up 16px in the **same window**,
  so the space freed by the move-up is filled by the subline on the same frame with no gap; f46-72 completely still for 26f;
  f72-83 the whole scene `scale 1 to 1.2` + `blur 0 to 9px` + `opacity 1 to 0.45` (ease-in-quad), pushing in and defocusing
  to hand off to the next shot
- **Look (demo)**: the first word enters with 8px to 0 defocus within 6f; during the shrink, momentary defocus by scale velocity (≤3.5px, zero once settled);
  ground is a low-contrast mesh of indigo key light + a touch of warm spill + grain + vignette
- **Accent word**: an exact-match word switches to the accent color (in the demo the brand name `video-shotcraft`). The moment the brand word is pushed into place
  carries its own highlight, no second action needed

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| First word starting multiple | initialScale 2.3 | 2.3 lets the first word overflow the frame horizontally just a little (reads as "too big to fit"); <1.8 it is just "slightly larger text" and the impact is gone |
| Push-in | pushScale 1.06, filling the 12f hold | 6% is the smallest perceptible amount of "still coming toward the viewer"; >1.15 reads as a reverse bounce during the shrink |
| hold | 12f | How long the first word has the frame alone; <8f viewers cannot finish a long word, >20f the sentence rhythm collapses |
| Shrink | 12f, ZOOM_EASE | Same curve as the left slide; giving the shrink its own faster curve makes the line "finish shrinking, then slide", breaking into two beats |
| Left slide | assembleDuration 24f | Twice as long as the shrink: font size has settled while position is still moving, and this "glide tail" is where the cinematic feel comes from |
| Following word delay | wordDelay 6f (after the shrink starts) | Following words are released only once the first word starts shrinking; releasing them on the same frame crowds everything so you cannot see what is moving |
| Word stagger | wordStagger 4f | 4f reads as "pushed in one after another"; 0 sends the whole suffix in together, back to "whole sentence fades in" |
| Word push-in | wordDuration 12f, wordPush 0.5em | 0.5em is "just outside the slot"; >1em reads as flying in from off frame and fights the first word's direction of convergence |
| Word fade-in | wordFade 2f | Deliberately very short. >6f words read as "emerging" and the mechanical feel of the push-in is lost |
| Size / weight / tracking | 96px / 600 / −0.03em | Negative tracking keeps it from falling apart at 2.3x; large text with positive tracking reads as a "slogan banner" |
| Move-up + subline | f34-50, −56px, subline in the same window | Both must share the window: moving up first and then showing the subline adds an empty beat |
| Still | 22f | Readable time after landing; below 15f viewers cannot read the subline |
| crash | last 12f, scale to 1.2, blur to 9px | This is the **first half** of a transition, and its motivation must match the next shot's first frame; when played alone it looking "unfinished" is normal |

## Known pitfalls
- **Wrong pivot means a jittering baseline**. `transform-origin` must be the pair "first word center % + baseline px".
  With the line box center (default `50% 50%`) the scale and left slide pull against each other, and the baseline visibly jumps in the last few frames
- Do not estimate the baseline. Rules of thumb like `lineHeight × 0.8` are off by a few pixels across fonts, which becomes
  a dozen-plus pixels of jitter at 2.3x. The `offsetTop` of a zero-size inline-block ruler is the only reliable reading
- During `delayRender` the whole line is `opacity: 0`, and it **must** be. Otherwise the first frame before the pivot is measured flashes
  a misplaced large word, which in the final cut is one dirty frame
- Layout is measured on mount, so **the result changes with the render environment's fonts**: when cross-platform font fallback differs, the line width
  drifts as a whole (and the first word's ratio changes with it). If that matters, hard-code the three measured values as constants
- `scale` / `translate` are separate CSS properties (not the `transform` shorthand). Mixing them lets one
  be overridden; to merge into `transform` you must guarantee the `translate` then `scale` order yourself
- A space between words placed inside the word span gets clipped by the line box (see above). The bug is barely visible at small sizes; at 96px
  all the words visibly stick together
- The first word must be a **short word**. Something like "Introducing" at around 10 characters is just right; a first word over 14 characters overflows both sides of the frame at 2.3x
  and viewers cannot read its end
- Give the accent color to one word only. With two colored words viewers do not know which to remember, and the highlight on landing becomes
  a "colored title", erasing the meaning of the action
- The closing crash is the first half of a transition, not an ending. Used alone as a film's end it looks "cut off"; to end on it, replace
  the crash with a still hold or a fade out

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/lead-word-zoom-assemble/
(LeadWordZoomAssemble.tsx)
