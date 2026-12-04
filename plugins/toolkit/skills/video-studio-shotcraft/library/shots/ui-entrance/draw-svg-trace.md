---
id: ui-entrance/draw-svg-trace
name: "Draw SVG trace"
summary: "Stroke-growth outline: an ink line with a visible pen tip runs once around an element's outline and \"draws\" it, flashes black at closure to hand off, and the content fades in; the same pattern can draw an underline under a title"
use: "A called-out entrance for a single card, chart, or title; element-level technique (the full-page blueprint trace belongs to wall-reveal-moves variant B)"
duration: "132f (preview 10f + stroke 40f + black flash handoff 16f + underline 18f + hold 40f, about 4.4s)"
energy: 3
tags: [draw-on, stroke, svg, outline, underline, typography]
---

## Intent
"Drawn into being" is the most natural entrance metaphor for a paper-and-ink look: the element does not fly in or fade in,
it is traced on the spot by an invisible pen. The library's wall-reveal-moves variant B already has the full-page
blueprint version (full-screen wireframe drawn section by section + areas lighting up); this card is its **element-level close-up**:
one line, one subject, one closure, a visible pen tip, a readable direction. It fits the "next we talk about this"
call-out moment. The second use is a growing title underline: the same pattern in a short 18f version, one hand-drawn
stroke of emphasis on a key word, a natural relative of the marker-pen style token.

## Motion essentials
- **No perimeter measurement**: set `pathLength={1}` on the SVG rect/path, strokeDasharray="1",
  dashoffset 1→0 (40f Easing.inOut(cubic)). No getTotalLength needed
- **Pen tip**: layer three short tapering dashes on the same path (0.04/6.4px → 0.024/8px → 0.011/9.6px), dashoffset = tip length − p,
  so they run at the front by construction. Add a solid nib positioned exactly by rounded-rectangle arc length (with a drop shadow).
  Without a pen tip it is just "a border getting longer"; with one it is "someone drawing"
- Preview: at 0-12f, crop marks grow out of the four corners first (print registration marks, staggered 2f), over a layer of drafting-paper dot grid that is sharp in the center and fades at the edges.
  There is an image from frame 1, and viewers learn "something is about to be drawn here". At closure the crop marks pop outward 22px and fade
- Closure flash: at 50-52f the stroke goes pure black + thickens 6→11px, then out back down over 52-58f.
  On a white background, darken and thicken; do not glow (ruling)
- Handoff: at 56-66f the stroke layer fades out and the element's own hairline border fades in. From 50f the card base takes ink and the card rises from flat (its shadow grows),
  content goes from blurred to sharp + floats up top to bottom staggered 3f, and bars grow from the baseline staggered 1.5f. Closure means "drawing done", and the content follows by "coloring in"
- Second use: at 74-92f a vermilion marker underline is drawn under the key word "100%" (a slightly curved hand-drawn path, pen tip following), and it stays after drawing

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Stroke speed | one full loop 40f (10→50f, inOut cubic gives breathing at start and end) | <28f does not read as "drawing", >60f reads as loading |
| Main line / pen tip | main line 6px; pen tip three tapering segments, thickest 9.6px, nib r 7.5 | A pen tip ≤ main line thickness disappears into the main line |
| Closure flash | 2f to black + thicken to 11px, 6f back | Without this beat, "done drawing" has no period |
| Subject size | 1120×660, corner radius 28 (stroke rx the same) | The subject fills ~58% of the frame width so one stroke loop has the weight of "drew something big"; stroke rx must equal the card corner radius |
| Underline version | 18f out cubic one-way growth, 12px vermilion, path with ±5px hand-drawn curve, stays after drawing | Use on a single key word; ≥2 per screen reads as decorative lines |
| Ending | after the handoff, hold 40f (92→132f) with only a 0.9% very slow push | R1 |

## Known pitfalls
- The demo was tuned on a handmade video-shotcraft render report card (paper-and-ink look, "Cuts on the beat / 100%" + per-shot energy bars + logo wordmark signature); the parameters are a tuning starting point, not final production values.
  Validate against real material on first real use
- Same family as wall-reveal-moves variant B (full-page blueprint trace) and mutually exclusive with it: pick one per film;
  using both reads as announcing the same thing twice
- The stroke path must match the element's real outline (same corner rx). If the line draws a 14px
  radius and the element has 8px, the shapes mismatch at the handoff and the trick shows
- On real material, do not let the content fade in before closure: if content appears before the line finishes, the cause and effect of "drawing"
  breaks
- Draw one subject per call-out; several elements on the same screen each drawing a loop in turn reads as a loading animation

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/draw-svg-trace/
(DrawSvgTrace.tsx)
