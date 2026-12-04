---
id: opening/icon-field-colorize
name: Icon field colorize
summary: A grid of grayscale small icons fades in with stagger until it fills the screen, holds a beat, then several brand-color horizontal band waves sweep down the whole field very fast to recolor it. An opener or closer card for "lay out the full feature set first, then light up the brand in an instant".
use: Open by laying out the product's capability surface (icons = feature universe), then hit it with brand color in one move; feature collection pages, ecosystem or integration scale showcases, a lead-in before the title logo.
duration: "fade-in ~45f staggered + rest ~10f + recolor 12-45f + final-state rest; whole segment 3-6s (demo 170f: recolor on the 30f setting + title lockup + final hold 1s)"
energy: 3
tags: [ui-entrance, outro]
---

## Intent
First use grayscale to make "many" fully felt: hundreds of small icons float in with stagger and fill the frame, and grayscale keeps them reading as background texture that does not steal the scene. Hold a beat so the viewer registers "it is full", then brand color sweeps across the whole field very fast as horizontal band waves, and the gray world lights up in an instant. The critical point is that **the recolor is not a hard same-frame flip**. Measured on the source: within ~0.5s several color waves sweep downward in quick succession (blue covers the whole field first, then orange/green/red each cover lower row bands), and the final state is four layered horizontal color bands. The wave gives "lighting up" a direction and a speed; a hard flip only reads as swapping the picture.

## Motion essentials
- Icon field: 150-200 small icons in a grid (alternate rows offset by half a cell), 3-4 random gray levels. mulberry32 sets grouping, gray level and shape. The demo puts the icons into keycap-style rounded squares. On a dark field, grayscale = dark keycaps that are "not powered yet" (warm black base, hairline edge, top edge catching light, dark gray glyph); recolor = power on: the whole cap becomes a glowing color block + dark glyph + same-color bloom.
- Fade-in batches group by distance from the frame center (75%) + noise, so it reads as spreading out from the center.
- Fade-in: 10 staggered batches (4.4f between batches + <=3f jitter within a batch). Each icon gets a 0.6 to 1.06 to 1 micro bounce (one overshoot and settle) + a 10px rise.
- Rest one beat (~18f) so "full" gets read. In the last 10f the whole field dims 12% as a wind-up (an inhale) and returns to full when the first wave arrives.
- Recolor: several color waves advance by row, ~1.4f per row + 0.25f slight column tilt + <=1.5f per-icon jitter (a slanted wavefront, not a whole row on the same frame). Each wave covers downward from its own starting row, and later waves cover lower row bands, giving the multi-color horizontal bands in the final state.
- One icon recolors in 4f: the new color **fills the keycap top to bottom with a clip** (same direction as the wave, no opacity blending) + a 1.22x sine pop. After the fill, a 5f screen-blend white flash + bloom overshoot gives the wavefront a "powering on" quality.
- Light spill: once a row lights up, the stage behind it takes on a horizontal band of light in the same color (strength = fraction of that row already lit), so the whole field really brightens.
- Lockup: once the light settles, a radial dark scrim rises from the center (dims the center only, keeps the light at the edges). The video-shotcraft wordmark (kicker position) + a two-line 132px title "Every shot, / one place." rise word by word. Keep the second line narrower than the scrim, or the letter edges sit on bright keycaps.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Icon count | 170 (17x10 @1080p, cell pitch 108x106, keycap 66px) | <100 does not read as a "field"; >250 makes each one too small for the recolor pop to show |
| Total fade-in | ~48f (10 batches x 4.4f + last batch fade 7f) | Too fast reads as a flash-in; >60f and viewers lose patience before the payoff |
| Total recolor | Source ~12f for the whole field; demo ~30f | Faster hits harder; stretch it only for teaching or slow-paced pieces |
| Wave count and color | 4 waves, a same-family sunrise gradient (gold to amber to orange to coral red) | 1 wave = single-color lighting also works; four colors across hues (blue/orange/green/red) read as a rainbow, same-family segments read more like a brand |
| Row offset | 1.4f per row + 0.25f column tilt | Row offset >3f and the wave reads as a row-by-row scanner; 0 = hard flip |
| Recolor pop | 1.22x sine over 4f + clip fill | No pop and the wavefront is unreadable; >1.4x and icons fight each other |

## Known pitfalls
- The demo was tuned on hand-drawn simple icons. The parameters are a tuning starting point, not a production-final setting. Verify against real footage on first real use.
- Do not recolor with an opacity crossfade: semi-transparent warm color over a dark base passes through an olive or mud-gray tone (ruling). Wipe in with a clip. Also start the white flash only after the new color fully covers, or a white flash over semi-transparent layers looks gray.
- **The recolor must not be a hard same-frame flip.** Dense frame checks on the source confirm several quick sweeping waves (bear-app at 25fps dense frames: blue then orange/green/red finished within about 0.5s). A hard flip reads as a picture swap with no sense of "lighting up".
- Icons need recognizable solid simple shapes (heart, star, lightning, checkmark...). Abstract color blocks do not carry the "feature universe" meaning.
- Split with theme-switch-moves: that card is a light/dark theme switch of a UI. This card is brand-color lighting of a decorative icon field and carries no interface meaning.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/icon-field-colorize/
(IconFieldColorize.tsx)
Source footage: bear-app.mp4 ≈0.0-3.0s
