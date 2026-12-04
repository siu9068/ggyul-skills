---
id: interaction/hashtag-to-pill-materialize
name: Hashtag to pill materialize
summary: A topic word typed into a solid object. "#word" is typed in the center (solid red cursor, always on), a 1-frame hard cut turns it into a wide pill tag, after a hold it shrinks and moves left into the page's tag slot, then another 1-frame hard cut reveals the finished page. The rhythm skeleton is "two hard cuts and one slide".
use: Demo segments for tag, category, or keyword features (tagging in a notes app, topic aggregation); the three-part narrative "input, becomes a UI object, settles into the finished product".
duration: "120f (4s): typing ~40f + hard-cut pill hold ~18f + shrink-move ~14f + rest after hard-cut reveal ~1.2s (original footage 18-21.5s)"
energy: 3
tags: [interaction, typography, hard-cut, tags, materialize]
---

> Energy: Medium (crisp and clean; the punch comes from hard cuts, not bounces)

## Intent
The usual way to turn text into an object is a fade/morph/unfold. A frame-level breakdown of the original
footage shows Bear does the opposite: **materialization is a 1-frame hard cut**. One frame is still text +
cursor, the next frame is the complete pill, with no unfold, no cross-fade, no bounce. The hard cut gives a
"snap, done" certainty; any gradient softens the "object" into an "effect". The skeleton of the whole segment
is **two hard cuts sandwiching one slide**: hard-cut materialize, then smooth shrink-move into place, then
hard-cut reveal of the finished page. The only continuous motion (the shrink-move) is framed by two hard cuts,
which is why it looks both fast and steady. This rhythm skeleton is the crux; change the nature of any of the
three parts (hard cut into a gradient, slide into a hard cut) and the whole card collapses.

## Motion essentials
- Typing segment: geometric sans (Futura feel) types "#word" in the center, **solid red cursor always on, no
  blink** (measured on the original footage; do not add blink); human rhythm 4-6f per character with
  deterministic jitter.
- **Materialize = 1-frame hard cut**: the text + cursor layer disappears entirely, and on the same frame a light
  gray pill without an outline + icon + word appears (same font size, same position and size; # is replaced by the
  icon); only a 3f 1.03 to 1 micro-settle is allowed to avoid stiffness.
- Pill hold ~0.6s, then one bezier easeInOut segment shrinks and moves it left (~0.55x, ~14f) into the page's tag
  slot; position and scale share the same curve and the same start and end, with no split mid-way.
- After landing, **another 1-frame hard cut** reveals the finished page: background color/title/body/pill colors
  all change on the same frame, then it ends truly still.
- Implementation note: draw the pill at the large font size and scale it as a whole with transform, and
  transformOrigin must be 0 0 with translate applied first, or the landing center drifts.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Typing rhythm | 4-6f per character (original ~6 characters per second), mulberry32 jitter | Even intervals read as machine typing; the cursor must stay on (**measured on the original**, no blinking) |
| Materialize | **1-frame hard cut** (frame-level measurement of the original shows no transition at all) + 3f 1.03 to 1 micro-settle | Adding a fade-in/unfold immediately downgrades it to an ordinary morph; micro-settle >4f reads as a bounce |
| Pill geometry | 740×236@1920 (**measured on the original** 493×157@720p ×1.5), no outline | The pill has to be "oversized" to feel solid; adding an outline reads as a button |
| hold | ~18f (0.6s, **measured on the original**) | <12f and it flies off before the viewer sees what the pill looks like |
| Shrink-move | ~0.55x (**measured on the original** 273/493), 14f, bezier(0.5,0,0.25,1) | Scale and position must share the curve; tuning them separately reads as two animations |
| Reveal | landing +3f, then a 1-frame hard cut to the full page | If the reveal is a transition, the second hard cut is gone and half the skeleton collapses |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not
  production final values; validate against real assets on first production use.
- Overlaps in territory with typewriter-moves (typing presentation) and ui-to-brand-morph (gradient
  shape-morphing): the crux of this card is **hard-cut materialization, not gradient morphing**. If you want to
  add a transition, use those two cards instead of modifying this one.
- An early version invented a "pill flies in and slides down into a note card" segment; checking against the
  original footage disproved it and it was cut. Do not revive the flight segment.
- The default transformOrigin 50% 50% makes the scaled landing center drift by (1−s)×half width; you must use
  origin 0 0 + translate to the target center, then scale (commented in the demo).
- Remaining gaps against the original: Futura fallback weight, body spacing in the reveal frame off by about
  ~10px; rhythm and hard-cut timing are aligned frame by frame. The demo content was switched to the
  video-shotcraft world (original "#music" + note icon became "#shots" + clapperboard icon, finished page
  "My favorite shots"); the topic word has the same length as the original word, and the pill geometry is unchanged.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/hashtag-to-pill-materialize/
(HashtagToPillMaterialize.tsx)
Original footage source: bear-app.mp4 18-21.5s
