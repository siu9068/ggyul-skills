---
id: interaction/glass-pill-dictation-typing
name: Glass pill dictation typing
summary: A fixed-width glass pill pops in at about 1.25x and eases down into place, with an accent-colored warm light inside that fades in from light on the left to dense on the right. The cursor leads, then a dictated sentence is typed at a steady pace, and the light (along with the ambient light behind the pill) recedes as typing progresses, ending as a neutral frosted-glass bar.
use: Entrance of a voice or AI input field; an interaction prompt shot for "talk to it"; a quiet transition beat between high-energy segments.
duration: "about 3.3s (100f@30fps)"
energy: 1
tags: [interaction, voice-input, glassmorphism, typing, ai-input]
---

> Energy: Low (the quietest beat of the film; only the light is receding)

## Intent
"The light goes out with input" tells a very small story: while on standby it glows (waiting for you to
speak), and the moment you speak it gives its light to the text. In 3.3s it does only three things: pop in,
type, light recedes. Any extra action (bounce, color change, icon animation) would stop this beat from
being a rest.

## Motion essentials
- Pill 1240×132, corner radius 66, `padding: 0 20px 0 58px`, **fixed width** (does not stretch with typing);
  dictation text 56px, a 92px round waveform button at the right end.
- Entrance `scale 1.25→1`, snappy (strong ease-out) 20f; opacity is full in the first 2f, so it is "there" first
  and then settles; for 14f before settling it carries a 6px to 0 depth-of-field blur (the enlarged segment reads
  as "closer to the lens").
- Material: `backdrop-filter: blur(26px) saturate(1.3)` real frosted glass (the warm light blobs behind are
  diffused by it), a white volumetric gradient bright on top and darker below + 1.5px white outline + a highlight
  line along the top edge fading out at both ends + an inner dark edge along the bottom + a two-layer warm drop
  shadow.
- Embedded accent light: `linear-gradient(90deg, α0 → α.18 @38% → α.62 @78% → apricot α.95 @100%)`, light on the left
  and dense on the right, plus a screen-blended highlight blob in the lower right. The light is
  **inside** the pill.
- Typing: the cursor leads at f2, characters start at f8 at a steady 2f per character to lay out 28 characters;
  the cursor is removed at f66-74.
- Light goes out with `g = 1 − smooth(f10→f72)`, in the same window as typing; `g` drives four things at once: the
  gradient inside the pill, the warm "sun" behind the pill, the floor reflection under the pill, and the waveform
  button (solid warm to neutral outline); outer glow `60g px`.
- Waveform: 5 vertical bars with base heights `[30,16,24,13,20]` (tall on the left, short on the right), with
  `±2.4·sin(f·0.5 + i·1.7)` very light breathing on top.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Pill fixed width | 1240px (≈1.8x the full sentence width) | **Fixed width is the key**: stretching with the text reads as a chip, not an input bar |
| Entrance scale | scale 1.25 to 1, snappy 20f | 1.25x is the amount for "dropping back from in front of the viewer"; 1.5x becomes a pop-up |
| opacity timing | jumps to full in the first 2f (before the scale settles) | Fading in in sync makes it look like it "gradually appears" and loses that slight sense of solidity |
| Embedded light | 90deg, 0 to .18@38% to .62@78% to .95@100% | The light must be inside the pill; switching to an outer glow reads as "pending notification" rather than "pending input" |
| Typing | 28 characters, from f8 at a steady 2f per character | Adding ease reads as "someone is hesitating"; dictation is steady |
| Light goes out | 1 to 0, f10 to f72 smooth | Sharing the window with typing is the only causality in the film: the light yields to the text |
| Ambient light follows | warm light behind 0.15+0.6g, floor reflection 0.22g | If only the pill dims and the environment stays, "light recedes" is unreadable in a bright scene |
| Waveform bars | 5 bars, ±2.4px | At 6px amplitude it becomes an active "recording" state, contradicting "standby" |
| Cursor | leads at f2, removed at f66-74 | The cursor appearing before the text is the signal that "the input field is ready" |

## Known pitfalls
- backdrop-filter only blurs the layers **behind** it: the warm light blobs must sit under the pill (drawn first
  in the same stacking context). If the blobs are too far from the pill, the frosted glass looks like a flat white
  board.
- In a bright scene the light/dark contrast is much smaller than in a dark scene: the embedded light needs apricot
  saturation at .95, and the ambient light behind must recede with it, or "light recedes" does not land. For a dark
  version, switch the stage back to near-black and desaturate the light color; the curves do not need to change.
- The waveform bars breathe continuously (not controlled by g), so the first and last frame heights differ. When
  used as loop material, set the frequency to an integer multiple of 2π/duration.
- Typing progress is `floor(p·len + 1e-6)`. The epsilon prevents the last character from failing to appear at the
  exact integer point due to floating-point error; do not delete it.
- The two variables WARM / APRICOT are the brand colors shared by the embedded light, outer glow, ambient light, and
  button; when switching projects, change only these two.
- If the sentence length changes, adjust the pill fixed width (keep it ≈1.8-2x the sentence width) and the typing
  window together.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/glass-pill-dictation-typing/
(GlassPillDictationTyping.tsx)
