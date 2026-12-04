# Measured motion numbers

Source: motionmaxxing (github.com/Tejashmakwana/motionmaxxing, Apache-2.0, commit 8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c), `references/motion.md`, `transitions.md`, `type.md`, `ui-demo.md`, `close.md` and the eases in `runtime/motion.js`. Modified: numbers re-expressed for HyperFrames, upstream runtime APIs removed. Licence and notice copies are in `../licenses/motionmaxxing-LICENSE.txt` and `../licenses/motionmaxxing-NOTICE.txt`.

Use this file when a tween needs a duration, an ease, a stagger gap, a travel distance or a hold length. `motion-design.md` decides what moves and why; where the two disagree, `motion-design.md` and the HyperFrames rules win, and the disagreement is named in the last section.

## Contents

1. Reading the numbers
2. Duration by property
3. The twelve measured eases
4. Entrances and exits
5. Overshoot, stagger, holds
6. Camera
7. Blur and smear
8. Transitions between beats
9. Type cadence
10. UI demo
11. Close and CTA
12. Porting stepped motion to renderAt
13. Dropped or overridden

## 1. Reading the numbers

The numbers come from motionmaxxing's frame-sampled measurements of human-made launch and explainer films: 50 short moments (hook 12, turn 8, proof 24, cta 6) and 4,288 distinct moves, staggered siblings counted once. "Median" and "p25/p75" are over those moves. Values from a single film are marked "one film" and are a signature, to use once.

- Frames are at 30 fps. 1 f = 0.033 s, 3 f = 0.10 s, 6 f = 0.20 s, 10 f = 0.33 s, 15 f = 0.50 s, 30 f = 1.0 s. When the storyboard runs at another fps, convert through seconds (`seconds = frames / 30`), never by copying frame counts.
- Pixel values were measured on a 1280x720 stage. They are given here as % of frame width (W) or height (H); a raw px figure is still at 1280x720 and is multiplied by 1.5 for 1920x1080. Blur radii scale the same way.
- Speeds "px/f" are per frame at 30 fps; multiply by 30 for px per second.
- GSAP takes seconds: `duration: 12 / 30`.

## 2. Duration by property

| Property | Frames p10 / p25 / median / p75 / p90 | Median s | Travel p25 / median / p75 |
|---|---|---|---|
| translate x | 3 / 6 / 12 / 24 / 38 | 0.40 | 1.5 / 4.8 / 15% W |
| translate y | 3 / 6 / 12 / 22 / 33 | 0.40 | 2 / 8.5 / 25% H |
| scale | 3 / 5 / 10 / 22 / 36 | 0.33 | change of 0.11 / 0.25 / 0.55 |
| rotation | 3 / 6 / 11 / 21 / 34 | 0.37 | 11 / 25 / 124 deg |
| opacity | 2 / 4 / 6 / 12 / 20 | 0.20 | to 0.73 / 0.96 / 1.0 |
| blur | 3 / 4 / 7 / 10 / 14 | 0.23 | 2.5 / 5 / 10 px (x1.5 at 1080p) |
| width or height | 2 / 4 / 8 / 16 / 23 | 0.27 | 15 / 56 / 228 px (1280 stage) |

All moves pooled have a median of 10 f (0.33 s). 13% are 2 to 3 f snaps and 12% run past 1 s. A film built on 20 to 30 f ease-outs everywhere is slower than every film in the sample.

Default with no other information: translate and scale entries 12 f (0.40 s), opacity 6 f (0.20 s), blur 7 f (0.23 s). Treat 6 f and 24 f as the normal range.

Entry and exit medians, frames (p25/p75): translate x 12 (6/23) in, 14 (7/27) out; translate y 12 (6/22) in, 13 (7/24) out; scale 11 (6/22) in, 10 (5/24) out; rotation 10 in, 10 out; opacity 6 in, 7 out; blur 8 in, 7 out.

| Beat role | Translate or scale entry | Exit | Opacity in/out | Ease-in share | Overshoot share |
|---|---|---|---|---|---|
| hook | 12 to 14 f | 10 to 12 f | 6 / 6 f | 23% | 12.3% |
| turn | 12 to 15 f | 14 to 16 f | 5 / 6 f | 33% | 11.3% |
| proof | 12 to 14 f | 12 to 16 f | 7 / 7 f | 27% | 5.7% |
| cta | 6 f (0.20 s) | 9 to 13 f | 4 / 6 f | 30% | 4.3% |

## 3. The twelve measured eases

motionmaxxing fitted twelve curves to clusters of real moves; 89% of measured moves sit within 0.12 of one of them. Every function below is a plain `t => progress` map with no state, so GSAP takes it directly as `ease` and it is safe under seeking. The math is the upstream runtime's, re-typed; the compact form below matches the upstream functions to within 1e-16.

```js
// Measured eases. Math from motionmaxxing runtime/motion.js (Apache-2.0), re-typed.
const norm = f => { const n = f(1); return t => (t <= 0 ? 0 : t >= 1 ? 1 : f(t) / n); };
const spring = (c, w) => t => 1 - Math.exp(-c * t) * (Math.cos(w * t) + (c / w) * Math.sin(w * t));
const ME = {
  crashIn:    norm(t => (1 + 2 * Math.exp(-t / 0.218)) * (1 - Math.exp(-t / 0.19))),
  popOver:    norm(spring(2.67, 4.36)),
  bounceHard: norm(spring(1.34, 5.07)),
  snapSettle: norm(t => 0.942 * (1 - Math.exp(-t / 0.118)) + 0.058 * t),
  softLand:   norm(t => 1 - Math.exp(-3.41 * t)),
  whip:       norm(t => 1 - Math.pow(1 - t, 2.52)),
  glide:      norm(t => 1 - Math.pow(1 - t, 1.7)),
  cruise:     norm(t => t),
  softInOut:  norm(t => Math.pow(t, 1.42) / (Math.pow(t, 1.42) + Math.pow(1 - t, 1.42))),
  gentleIn:   norm(t => Math.pow(t, 2.07)),
  accelExit:  norm(t => Math.pow(t, 2.6)),
  crashOut:   norm(t => Math.pow(t, 3.97)),
};
tl.fromTo(card, { y: 40 }, { y: 0, duration: 12 / 30, ease: ME.softLand, immediateRender: false }, 2.4);
```

If the scene already loads CustomEase (vendored as `gsap-api.md` says), the strings below reproduce the curves. "Error" is the largest vertical gap between the string and the function over t in [0, 1], computed numerically. "Built-in" is the nearest stock GSAP ease and its error.

| Ease | % done at t 0.1 / 0.25 / 0.5 / 0.75 | Frames p25 / median / p75 | CustomEase string | Error | Built-in (error) |
|---|---|---|---|---|---|
| cruise | 10 / 25 / 50 / 75 | 6 / 9 / 16 | `none` | 0 | `none` (0) |
| glide | 16 / 39 / 69 / 91 | 7 / 10 / 18 | `M0,0 C0.516,0.879 0.871,0.996 1,1` | 0.0002 | `sine.out` (0.021) |
| softInOut | 4 / 17 / 50 / 83 | 6 / 9 / 16 | `M0,0 C0.337,0.066 0.663,0.934 1,1` | 0.0009 | `sine.inOut` (0.027) |
| softLand | 30 / 59 / 85 / 95 | 6 / 12 / 21 | `M0,0 C0.218,0.768 0.505,0.942 1,1` | 0.0004 | `power2.out` (0.036) |
| gentleIn | 1 / 6 / 24 / 55 | 6 / 9 / 17 | `M0,0 C0.299,0 0.631,0.236 1,1` | 0.0009 | `power1.in` (0.013) |
| snapSettle | 54 / 84 / 96 / 98 | 6 / 11 / 29 | `M0,0 C0.135,1.064 0.306,0.942 1,1` | 0.002 | `expo.out` (0.044) |
| whip | 23 / 52 / 83 / 97 | 8 / 13 / 21 | `M0,0 C0.379,0.956 0.728,1 1,1` | 0.0004 | `power2.out` (0.064) |
| accelExit | 0 / 3 / 16 / 47 | 9 / 13 / 19 | `M0,0 C0.288,0 0.632,0.043 1,1` | 0.0008 | `power2.in` (0.053) |
| crashOut | 0 / 0 / 6 / 32 | 11 / 17 / 31 | use `power3.in` | | `power3.in` (0.003) |
| popOver | 10 / 46 / 96 / 108, peak 1.077 at t 0.72 | 11 / 15 / 27 | `M0,0 C0.296,0.148 0.298,1.391 1,1` | 0.010 | none; best stock ease is off by 0.18 or more |
| crashIn | 91 / 118 / 110 / 103, peak 1.18 at t 0.27 | 9 / 10 / 27 | `M0,0 C0.124,1.819 0.231,0.979 1,1` | 0.007 | none; `back.out(3)` is off by 0.40 |
| bounceHard | 13 / 62 / 138 / 139, peak 1.475 at t 0.62 | 11 / 22 / 28 | `M0,0 C0.067,0 0.133,0.195 0.2,0.436 C0.267,0.677 0.333,0.955 0.4,1.15 C0.473,1.365 0.547,1.476 0.62,1.475 C0.68,1.475 0.74,1.407 0.8,1.316 C0.867,1.215 0.933,1.091 1,1` | 0.002 | none; `back.out(2)` is off by 0.35 |

popOver is a late lean: `back.out(1.7)` peaks at 1.10 near t 0.58 and is the stock "bounce every pop" look the sample avoids. bounceHard needs the five-segment path; one cubic is off by 0.024.

Which ease for what, with its usual length:

| What moves | Ease | Frames |
|---|---|---|
| Card, panel or modal landing | softLand | 12 (6 to 21) |
| Hero card in close-up, hero entry, CTA card | snapSettle | 11; 6 inside a CTA |
| Whole word arriving | softLand; hero first word snapSettle | 12 to 15; 10 to 18 |
| Logo dropping from 3.5x | snapSettle, then cruise creep | 18 to 30 |
| Camera push, slow pan | glide or cruise | 10 to 22 |
| Camera pull-off, exit into a cut | accelExit or crashOut | 13 to 17 |
| Whip, arriving half / leaving half | whip / accelExit | 7 to 8 / 6 to 10 |
| Drift, creep, counter roll | cruise | 26 and up |
| Fade | cruise; softInOut for colour ramps; gentleIn for fade-out starts | 4 to 7 |
| Blur-in / blur-out | glide or softInOut / gentleIn | 4 to 8 / 7 |
| Press down / release | glide / softLand, or popOver for a +5% rebound | 2 to 6 / 6 to 10 |
| One physical reward per film | popOver, rarely bounceHard | 15 / 22 |

Landing moves (ending nearer rest) ease out 58% of the time and ease in 16%. Leaving moves ease in 37%; scale exits 42% and blur exits 63% accelerate. So exits that cross the frame or end on a cut accelerate and end at full speed (peak speed near t 0.9), while shrink-to-centre exits, blur-outs and things swept by a camera may still ease out or run linear.

## 4. Entrances and exits

An entry moves on two or more decaying channels at once. In the sample, transforms carry 71% of entries, blur-in 8%, opacity alone 12%, a one-frame hard cut 16%. Opacity is a 4 to 6 f helper from 0.12 to 0.3 up to 1, never the whole entrance.

| Channel | Start state | Decays over |
|---|---|---|
| Offset, words and lines | 3 to 7% H below the slot, or 3% W to the entry side; a hero first word 10 to 24% H, offsets shrinking word by word | 12 to 15 f, tail 0.4 to 0.6 s |
| Offset, cards and panels | rise from 60% H below, or slide 14% W; already partly open on the first frame | 62 to 72% of travel in the first 4 f |
| Scale, identity objects | start 1.4 to 5x and come down, or no smaller than 0.3 to 0.6x | 8 to 30 f |
| Blur | 3 to 6 px type, 8 to 12 px status words, 12 to 17 px hero numbers, 18 px logo (1280 stage) | 4 to 8 f |
| Colour | accent tint fading to ink | 4 to 17 f |

Oversized arrivals, one film each: a wordmark from 3.75x reaches 2.29 on the first frame (39% of the drop), 86% by 6 f, 1.0 at 20 f (0.67 s), then creeps to 0.93; a calm brand mark from 1.86x covers 48% in 0.13 s, 67% by 0.33 s and the last 0.5% over 2 s; an emblem's excess halves every 2 f while its blur goes 18, 9, 4, 2, 0.6, 0 px. Spend a big start once per film; a calm brand may arrive at 1.1x on a long ease. Growth from small is right only when the growth is the content: a 1-f-apart tile cascade (0 to 1.12 to 1.0), a dot that becomes the next scene's surface.

| Exit | Numbers |
|---|---|
| Accelerate off frame | ease-in over 6 to 10 f, speed rising from 17 to 111 px/f; object stays sharp |
| Shrink into the centre | to about 0.3 scale, accelerating, over 0.24 s |
| Clip edge through text | the edge crosses the line in 5 f, accelerating, while the line slides the same way |
| Words out | 1 f apart, 3 to 4 f each, rising 7% H and greying; overlap the next entrance by about 2 f |
| Hard cut | 1 f; 25% of measured exits |
| Single-object fade | linear 10 f, or stepped over 4 to 5 f; one object only, never a whole scene |

Exits are 60% moves, 15% fades, 25% hard steps. A stroke or highlight leaves with new motion (its tail pushes on), never its entry reversed.

## 5. Overshoot, stagger, holds

Overshoot: 8.8% of moves of 4 f or longer pass their mark by more than 3%. The median overshoot is 19% of that move's travel, and 88% of them peak after 35% of the duration (median t 0.65 to 0.70): a slow lean past the mark, not a quick spring. Real sizes are small: a button to 1.055, a badge +4%. Use popOver at most about one move in eight in hook and turn beats and one in eighteen in proof and CTA. The film gets one visible spring as a payoff: snap to 0.9 of the target, spring to 1.0 over about 0.17 s, children on a 2 f stagger with about 6% H overshoot.

Stagger, from 97 groups:

| Gap between sibling onsets | 1 f | 2 f | 3 f | 4 f | 5 f | 6 f | 7 to 9 f | 10 to 14 f | 15 to 24 f |
|---|---|---|---|---|---|---|---|---|---|
| Share of gaps | 56% | 13% | 8% | 6% | 7% | 2% | 3% | 1% | 4% |

The per-group median gap is 3 f (p25 to p75: 1 to 5 f), median group size 4. By role: hook 3 f, turn 1.5 f, proof 2.2 f, CTA 8 f (0.27 s). Each move runs about twice the gap (gap divided by duration has a median of 0.5), so tails overlap. Use uneven gaps such as 3, 2, 2, 2, 2, 2 f; 55% of measured groups are uneven, and a constant gap reads as a loading list. Letters, tiles and rows run 1 to 3 f apart; whole words 2 to 5 f, or 8 to 12 f when a voice leads.

Holds and stillness. In the short measured moments, motion was on nearly every frame, but whole human-made films are calmer, with long quiet stretches. Measured payoff holds: a readable list 0.8 s, a settled pile of shapes 0.8 to 1.0 s, a static lockup 0.67 s, a single number 0.47 s. A designed pause before a payoff runs 0.6 to 1.5 s. Under HyperFrames, a hold is owned by a named route (section 13), and a title that has landed stays still.

A clip ends mid-motion: an accelerating exit, a still-shrinking lockup, a pan that has not settled. Ending at rest was seen in one film.

## 6. Camera

Keep every UI part in one camera group that moves as a single transform; the cursor, a dragged stack and screen-fixed headlines sit outside it. Prove the scale with a fixed texture (a dot grid pitch that doubles at 2x).

| Group | Multiplier p25 / median / p75 / p90 | Duration median | Ease |
|---|---|---|---|
| All pushes | 1.19 / 1.46 / 2.0 / 4.0 | 10 f (6 to 22) | 48% out, 31% in |
| All pulls | 1.15 / 1.32 / 1.72 / 3.7 | 13 f | 50% out, 31% in |
| Camera-wrapper pushes | 1.17 / 1.63 / 2.0 / 4.3 | 18 f | 52% out |
| Camera-wrapper pulls | 1.15 / 1.82 / 3.3 / 4.4 | 17 f | 62% in |

Size from duration: 1.25x for a 6 f punch, 1.4x for 12 to 18 f, 1.5x for 20 to 45 f, 2.4x only for slow drifts; a reveal pull about 1.8x on an ease-in.

- Reveal or reframe snap: scale drops to 0.56 to 0.77 of itself in one frame (2.50 to 1.41), then a softLand tail of 9 to 18 f (0.3 to 0.6 s) to rest. A creep before the snap (3.31 to 3.01 over about 12 f) and the release 12 f (0.40 s) after the last completion beat.
- Pan: two pushes with different accelerations, never one ease. One film: x 1.09 to 0.87 in 0.25 s, drift to 0.74 by 1.08 s, a second push peaking at 2.5% W per frame near 1.6 s, settled by 2.08 s.
- Whip: median 8 f, peak speed at t 0.25, peak displacement about 13% W per frame. The arriving half on whip (7 to 8 f), the leaving half on accelExit, the cut at peak speed, the new content moving along the same vector. A constant-size anchor (cursor, card) rides the pan.
- Parallax: layer speed ratios of 2 to 2.4x.
- Dive into a logo detail: constant octave rate, x1.5 to 2 every 2 f, 1 to 21.9x in 0.53 s, interpolated in log space: `scale = Math.exp(Math.log(21.9) * e)` with `e` from the ease.
- Micro drift while the camera "holds": at least 0.3% H or about 1 px per frame.
- Scrolling proof of volume: accelerate from 6 to 250 px/f (35% H per frame) over about 55 f, let the viewport run empty, decelerate over 9 f onto one readable block, hold it 0.8 s.

## 7. Blur and smear

Pick one blur language per film and keep it. Per-element smear suits consumer and premium films; crisp steps (no smear even on very fast moves) suit technical and developer films. Never mix.

- Directional smear on a fast move: blur along the travel axis only, peak on the move's first frame, roughly halving each frame and gone in 2 to 4 f. Lengths: word arrival 8 to 30 px, card 15 to 35 px, cursor 8 to 25 px, whip up to 65 px (100 to 140 px on a whip-out), all on the 1280 stage. Keep the length at 0.5 to 1x of that frame's displacement and under 15% W.
- Blur-resolve in place (status lines, CTA words): blur 12 to 0 px with opacity 0.1 to 1 in 4 f per word, words back to back.
- Rack focus behind a headline: blur the UI, not the type, up to about 11 px with 0.1 darkening; a readable backdrop holds at 4 px; focus returns over about 14 f by blur, not opacity.
- Blur-matched cut: the exit ramps blur over 3 to 8 f, the entrance starts at equal or more blur and resolves in about 8 f (0.27 s).

In HyperFrames, set blur from `t` (`filter: blur()` on the element, or an SVG `feGaussianBlur` with `stdDeviation="sx 0"` for one axis) through a tween or `renderAt`; a per-frame SVG filter can differ by seek order, so run SKILL.md step 8 on it. Whole-film shutter blur is HyperFrames' `data-motion-blur="on"` (`motion-design.md`), and it replaces per-element smear rather than adding to it.

## 8. Transitions between beats

The measured anatomy of a join: A accelerates into the cut over its last 3 to 8 f; the cut is one frame with no fade; B's first frame is already moving or already built; up to 3 empty frames may follow a whip; B's entrance continues A's vector. Plan A's last 6 frames and B's first 6 together, and carry one thing across (position within 2% of the frame, same scale, colour and velocity). Scene-to-scene crossfades did not occur in the sample.

| What changes | First choice | Numbers |
|---|---|---|
| Only state | Cut on motion with a carried object | cut at peak velocity; B starts mid-move |
| Ground, dark to light | The last action's effect grows into B's ground | a bead grows x1.5 to 2.2 every 0.05 s, 17x in total; or a ground colour ramp over 0.5 to 0.7 s timed to what leaves |
| Ground, hidden flip | A flat grey dip | 4 frames: 30%, 65%, one flat grey frame, then a veil |
| Distance | Scale cut in one frame with a content change in the same frame | 3.7x in 1 f; or snap 0.56 to 0.77 plus a 0.3 to 0.6 s tail |
| Content-heavy subject | Feathered wipe painted in B's ground | feather 31 to 42% of the wiped axis, 0.56 to 0.6 s; B's hero starts 0.1 s before the wipe ends; the wipe leads the voice by about 0.16 s |
| Text line to text line | Hard replacement, or a clip edge through the glyphs | 1 f; or 5 f accelerating |
| Question to answer | Two soft masks | erase front about 0.1 s ahead of the reveal front, leading edge 25 to 45 px |
| Field to logo or number | Hard-edged cells with stepped coverage | cells 1.5 to 2.5% W, coverage 90, 60, 35, 10, 0% over 0.33 s |
| Montage of range | Strobe of plates | first plate 2 f, then 4 f each |

Cut cadence: inside a beat cut every 0.3 to 2.3 s (0.7 to 1.3 s for stinger beats, 1.5 to 2.5 s for claim and product phases); scenes shorten toward the end and the last one lingers. Voice-led: land onsets on the spoken word. The sample's music-led cadence (0.33 s on a music grid, a constant 10 f interval) comes from promos with nothing to read; section 13 drops it for any shot that carries text, UI or narration.

## 9. Type cadence

Headlines arrive as whole words on the speech rhythm. Letter-by-letter typing belongs only in the product's own input field.

| Situation | Gap between word onsets |
|---|---|
| Fast hook phrase | 0.07 to 0.12 s (2 to 4 f), steady or speeding up |
| Standard headline | 0.12 to 0.20 s (4 to 6 f), speeding up toward the end |
| Voice-led, thoughtful | 0.25 to 0.40 s (8 to 12 f), irregular |
| Before the payoff word | 1.5 to 2x the base gap |
| List rows tied to voice | 0.7 to 1.0 s, on the spoken word |

With no voice, jitter the base gap by about 40% in a speech-like pattern. A word enters 3 to 7% H low (or 3% W to the side) on softLand: 59% of travel in 5 f, 80% by 10 f, 91% by 16 f. No overshoot, no opacity ramp.

- Accent on arrival: the film's one accent colour for 0.13 to 0.28 s from the word's first frame, decaying to ink.
- Phrase replacement: exits faster than entries, one word per frame at 3 to 4 f each, overlapping the next entrance by about 2 f. One measured case: in at 0.00 / 0.12 / 0.20 / 0.32 s, out at 1.00 / 1.04 / 1.08 / 1.12 s, next phrase from 1.16 s.
- Reading time after a line is complete: floor 0.45 s when a voice carries it, about 0.2 s per word for 2 to 5 words, 1.7 to 2.0 s for 6 to 8 words on two lines, 0.5 to 1.2 s for one number. These are faster than `motion-design.md`'s rule; see section 13.
- Typing rates by task: a viewer reading the content 14 to 30 chars/s; "someone typed a command" 70 to 85 chars/s in bursts of 3 to 6 chars per frame. Hand-author the rhythm: 6 to 10 f pauses after spaces, some two-letter states skipped, a slower last word. The caret appears 1 f before the first character and stays solid while typing; it blinks only in a later wait, about 0.25 s phases.
- Counters: one value per frame with step sizes shrinking toward the end, 15 to 23 steps in 0.5 to 0.9 s; the last 3 frames barely move. A hero claim lands on a round value, product data on an un-round one. Proof numbers that nobody must read appear whole.

## 10. UI demo

- Framing: crop to one object and magnify it with the camera (card 3.3x, prompt 1.6x, modal 1.4x). Readable text at least 4% H, the fragment at least 55% W or cropped by the edge.
- Cursor size at rest 4 to 6% W. Entry from oversize, scaled about its tip, covers about 60% of its travel in the first frame (first step 6% W), then a snapSettle tail; total 0.5 to 0.9 s, shrinking 15 to 20% near a close target.
- Cursor path curves and its heading turns with travel; peak about 80 px/f (6.25% W per frame, about 1.9 W/s). Straight lines only for drags.
- Park before acting: 2 f for an obvious button, 3 to 5 f for a switch, 5 to 15 f when the camera zooms onto the target. Finish the zoom before the press.
- Press: cursor 2 f down to 0.71 to 0.90 with its tip pushed 3% H down, 3 f back. Target reacts 0 to 1 f after the cursor's lowest frame, to 0.63 to 0.81 (0.97 for a quiet close-up); slower release, or one +5% rebound. No ripple ring; the response is a colour step, a tint, a sheen or a glow on the target. Measured pop-and-return pulses run a median 23 f total.
- Switch: two frames (knob moves, one pale in-between frame, full colour), starting about 1 f after contact.
- Cascade from one action: starts about 5 f after the master, 2 to 3 f per item with uneven gaps, 5 to 7 items, whole wave at most 0.6 s.
- Checklist: about 0.9 s per row (26 to 29 f); icon swaps in one frame while the row nudges 14 to 18 px right and back over 6 to 8 f; the next row's spinner starts 2 to 3 f before the previous check.
- Cursor exit: accelerate off frame at 4 to 6% W per frame, or shrink to nothing in place over about 9 f.

## 11. Close and CTA

- CTA supporting moves median 6 f (0.20 s), about a quarter on snapSettle and a quarter on softLand, no overshoot; stack gaps widen to about 8 f; a hero mark or button runs 18 to 30 f on snapSettle.
- A mark arrives decelerating from 1.5 to 3.75x, never from zero and never by fading up. One measured track (3.75x start, frames at 30 fps): 2.29 at f1, 1.33 at f6, 1.12 at f10, 1.0 at f20, 0.93 at f36.
- A button bloom from 0.60x on snapSettle: 31% of travel on the first frame, 1.0 at 20 f, blur 5 to 0 over 4 f.
- Cut before the release: the last 7 f accelerate (button 0.947 to 0.74, biggest step on the final frame), then a hard cut at peak speed; the release is never shown.
- Resolved lockup hold 0.6 to 1.4 s, with something tied to the mark still moving; the whole CTA beat at most 25% of the film. If you need to reach black, fade only the last text phrase (linear 10 f), one black frame, then build the lockup.
- Scenes before the sign-off shorten, the last lingers. One measured run: 1.7 s, 1.5 s, 0.8 s, 1.44 s.

## 12. Porting stepped motion to renderAt

Everything stepped is a pure function of the scene-local `t` inside `renderAt(t)`; nothing counts calls.

```js
const FPS = 30;                                     // storyboard fps
const f = Math.floor(t * FPS + 1e-6);               // frame index from t
const f2 = f - (f % 2);                             // "on twos": hold each pose 2 frames
// counter: precomputed values, one per frame from start frame s
el.textContent = VALUES[Math.min(VALUES.length - 1, Math.max(0, f - s))];
// glitch rects re-drawn each frame: seed by frame, never Math.random
const rnd = mulberry32(1234 + f);
```

For an on-twos layer, compute that layer's poses from `f2 / FPS` while the camera uses the raw `t`. Smooth tweens stay GSAP `fromTo` at absolute seconds on the scene's paused timeline with `immediateRender: false`.

## 13. Dropped or overridden

Dropped from upstream: their runtime and its API (`M.*`, `M.ease.*` names as code, `render.mjs --shutter`, `look.py`, cues, `director.md` gates), CSS transitions, per-frame `Math.random` glitch, render-time film grain, moment IDs.

Where HyperFrames or `motion-design.md` wins:

- Exit length. The sample's exits are as long as entries (13 to 14 f against 12) but accelerate; `motion-design.md` section 6 sets exits at 60 to 75% of the entry. Use that ratio and keep the accelerating curves.
- Seams. Wipes that start in A and finish in B, one-frame double exposures and two-frame ghosts show both sides at once and fail the zero-overlap seam gate. Build them inside one sub-composition, or use a cut mid-motion at the seam. HyperFrames caps hard cuts at about a third of seams and a film uses 2 to 3 transition types, so treat section 8 as a menu.
- Holds. Measured films keep a line drifting or shrinking while it holds; HyperFrames bans idle drift, breathe and float loops as sustained motion, and titles land and stay still. The "something alive" on a hold must be a named route: the camera with intent, a counter, a cursor, the next element.
- Cut cadence on music. Cut and change content on bars, not single beats, and never before the shot's reading time (`motion-design.md` section 10, the Shot length rule); the 0.33 s and 10 f music-led intervals apply only to a textless montage of range, at most one per film and 2 s long.
- Reading time. Use `motion-design.md` (about 0.5 s plus 0.3 s a word; the film's last line at least 2 s) for lines the viewer must read; the faster measured holds apply only where narration carries the words.
- Stagger. Keep a group's total stagger within 500 ms.
- Punch zoom. One-frame snaps and scale cuts are hard cuts inside a scene; on recordings the orchestrator's camera plan wins.
