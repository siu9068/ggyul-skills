---
id: typography/outline-word-fill
name: "Outline Word Fill"
summary: "A hollow word (thin warm-gray stroke, weight 500) shrinks from 3.2x into place with a fast-then-slow ease, a large dashed circle then contracts from 2.8x around it and rotates slowly, horizontal dashed lines extend inward from the frame edges left and right; the stroke brightens slightly first, then a solid white-hot word lights up on a hard cut within one frame, a single glow flash, and it holds."
use: "A heavy hammer beat for a single-word benefit or slogan; a \"nail\" shot on a rhythm hit; an emphasis frame in a brand film on a dark ground."
duration: "about 3.0s (90f@30fps, a short single beat + 36f settle)"
energy: 5
tags: [outline, word, hard-cut, glow, slogan, technical-drawing]
---

> Energy: 3.2x shrink + instant light-up, a short burst of high impact.

## Intent
Turning one word into a nail does not come from a slow fade in; it comes from **landing twice**: first the huge hollow word
shrinks rapidly into place (the size landing), then the stroke becomes solid white within one frame (the material
landing). The 1.5s in between, with the dashed circle contracting and the horizontal dashed lines extending inward, is the "aiming" process, a technical
drawing vocabulary that makes the light-up read as "confirmed". The fill **must be instant**: a slow sweep fill turns the
nail into a slow decorative animation.

## Motion essentials
(the demo is calibrated in native 1920×1080 coordinates and frame numbers; look = ember warm black · orange)
- Hollow word fast-then-slow shrink: `scale = mix(3.2, 1, ramp(f, 2, 11, EASE.snappy))`, fade in over 2-8f.
  **The shrink window is only 11f**, fast enough to be nearly a single impact; momentary defocus by scale velocity (zero once settled)
- Two word layers: `outline` (`color:transparent` + `-webkit-text-stroke:2px` warm gray) and `solid`
  (white-hot #fff5ee, initial opacity 0) stacked, 220px / **weight 500** Helvetica Neue
  (medium weight, not the title's 800; a hollow word that is too bold smears into a block)
- Large dashed circle (r=410, `dasharray 22 18`) + inner 72-segment tick ring (one long tick every 30°, slowly rotating in reverse) + four registration marks:
  fade in over 8-18f, `scale 2.8 to 1` contracting slowly over 8-52f (EASE.out, **44f, the slowest curve in the shot**); the main circle rotates at 0.22°/f,
  brakes to a stop at the moment of light-up ("locked"), and the inner ring keeps turning slowly so the hold section still breathes
- Horizontal dashed lines left and right (`dasharray 14 12`): over 28-46f they extend from the frame edges to 28px outside the circle edge, with crosshair dots at the line ends;
  above the lines, mono readouts "BEFORE 1 week" / "AFTER 4 hrs" turn "faster" into a before/after data pair (a week of hand keyframing vs one afternoon with video-shotcraft)
- Stroke preheat: 44-53f warm gray to bright orange-white with a little outer glow, giving the hard cut a "charging" prelude
- **Instant fill**: at frame 54 `lit = frame >= 54 ? 1 : 0`, solid and outline opacity hard cut, with no intermediate state;
  on the same frame the circle and horizontal lines lock to orange, and the right readout turns orange
- A glow that flashes and is gone: `flash = lit · (1 − ramp(f, 54, 8))`, two text-shadow layers white 14px + orange 60px, after decaying over 8f
  only a very faint orange halo remains; an impact ring expands 160px out from the circle edge and dissipates over 14f (only once); the stage key light pulses once in sync
- Settle: 56-70f the kicker inside the circle (small video-shotcraft logo + all-lowercase mono wordmark) and subline (40px, "One prompt to a finished promo.") rise, 70-90f hold, a very slow push 1 to 1.015 throughout

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Shrink | `scale 3.2 to 1`, 11f window, snappy | 3.2x is the amount for "backing away from your face"; <2x reads as an ordinary scale; a window >20f becomes a slow zoom and all impact is lost |
| Weight and size | 220px / **500**, about a third of the frame width | 700+ on a hollow word wraps a thin stroke around a large empty area and reads as balloon text; 500 is the sweet spot for hollow text |
| Stroke | 2px warm gray (138,118,104), preheated to bright orange-white before light-up | A thin stroke is "technical drawing" vocabulary; >4px becomes graffiti; without the preheat step the hard cut seems to come from nowhere |
| Dashed circle | r=410, `dash 22 18`, scale 2.8 to 1 (44f), 0.22°/f rotation, brakes at light-up | The 44f slow contraction is the shot's "breath", a fast/slow contrast with the 11f word shrink; compress the window to 20f and the two collide |
| Horizontal dashed lines | `dash 14 12`, 28-46f extending to 28px outside the circle edge | The extension end must stop outside the circle (not inside it); extending the full width reads as crosshairs, too much |
| Instant fill | hard cut at frame 54 (checked by frame, not a normalized time window) | **This moment is the whole point of the card**: any slow sweep (>3f) downgrades the nail into a decorative animation |
| Glow | white 14px + orange 60px, decays in 8f; impact ring 14f | Only a flash that vanishes reads as "lighting up"; a persistent glow reads as a glowing font and immediately looks cheap |
| Duration | 90f (3.0s): 36f hold after light-up | <20f after light-up and viewers cannot read the subline and readouts |

## Known pitfalls
- The demo was tuned on grayscale or placeholder material. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- **Only suits a single short word (demo `Faster`, 6 letters)**: font size 220 and dashed circle r=410 are a hard-coded
  set of coordinates. A longer word pushes through the circle, and the end of the horizontal line extension lands on the text; for
  two words or four Chinese characters adjust all three: `SIZE` / `R` / extension end
- `-webkit-text-stroke` is a prefixed property and only works in Chromium/WebKit; in Firefox the
  outline layer is fully transparent (the word suddenly appears only on the light-up frame). Remotion uses Chromium, so it is fine
- The instant fill must hard cut by **frame** (demo `frame >= POP`). An early version used a normalized time window `seg(0.742, 0.762)`,
  and when the clip got longer that window became a visible gradient several frames long. When changing duration, move only the `POP` frame number
- Dark ground only: warm black ground + thin stroke + glow is the entire effect; on a light ground hollow text
  is nearly invisible and needs a full recolor
- Heavily dependent on sound: the light-up frame must have one short heavy accent (metal, switch or low-frequency hit);
  this is half of the card's "nail" feel, for scoring discipline see sound-design.md; division of labor with
  word-relay-geometry: that card is a three-word relay (this card is a standalone and upgraded version of its first segment),
  and the two are not placed together in one film

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/outline-word-fill/
(OutlineWordFill.tsx)
