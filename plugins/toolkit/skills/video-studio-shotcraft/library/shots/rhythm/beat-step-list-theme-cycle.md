---
id: rhythm/beat-step-list-theme-cycle
name: "Beat-step list theme cycle"
summary: "A three-channel metronome. A list of adjectives on a dark field moves up one row per beat, a capsule fixed at the viewport center \"catches\" the next word and changes color, and the whole field's background changes on the same beat; row, color, and field are locked to one beat."
use: "Sections showing \"one product, many personalities / many themes\" (rapid modern/playful/expressive adjective runs); the densest-rhythm section of the film; syncing to music."
duration: "30f setup + 18f per beat x beat count + closing hold; 4 beats about 4.7s (demo 140f)"
energy: 5
tags: [typography, metronome, theme, list, beat-sync, color]
---

## Intent
Changing the theme color once is a feature demo. Changing it every 0.6 seconds, three times in a row, with "selected row + capsule color + whole-field background" all jumping on the same frame each time, makes a metronome. The cheapest variable switch produces the highest rhythm density in the film. There are two cruxes. First, **all three channels must lock to the same beat**: if any channel is half a beat late, the "jump together" degrades into three separate animations. Second, **the line between jump and slide**: the jump takes only the first 6f of the beat and the remaining 12f are fully still. The beat must "jump", not "slide"; a list scrolling at constant speed is just a list.

## Motion essentials
- The capsule is fixed on the viewport's center row and **does not move**; the list steps translateY per beat. It reads as "the capsule jumps to the next row to catch a new word", but what moves is the world, not the capsule.
- Beat length 18f (0.6s @30fps, about 100BPM), jump window only the first 6f of the beat: `snap(t) = 1-(1-x)^3.2` (steep ease-out), still for the remaining frames.
- All three channels share one driver: the same tInBeat feeds list displacement, the per-channel rgb cross-mix of capsule and background, and the capsule squash. One clock; no channel gets its own curve.
- The theme table changes pair per beat (demo "Make it modern → playful → expressive → BOLD → yours.": bone white / deep espresso, orange / deep plum, iris purple / deep indigo, mint / deep teal, sunflower yellow / deep navy). Capsule color and background are a matched light/dark pair, not independent random colors. Each theme also carries a font for the selected word (sans serif / rounded / serif italic / all-caps Futura), changed on the same beat. The reskin reads as "many personalities", not just a color change.
- Capsule = lens: outside the capsule is a uniform dim-white list; inside is a cropped copy of the same list (dark text + theme font). A word changes color and font only at the moment it crosses the capsule edge. Capsule width = measured width of the selected word + padding, interpolated on the same tInBeat.
- Capsule landing squash: vertical 1.14 to 0.96 to 1, horizontal inverse 0.97 to 1.01 to 1, finishing within the first 6f of the beat. At the catch, the capsule brightens + a same-color glow swells (exponential, retracts in about 3f).
- Unselected words fade by row distance from the viewport center (adjacent rows 42% white, -15% per additional row, slightly smaller font, far rows blurred). Top and bottom background gradients feather the viewport edges. The feather color must sync live with bgColor; hardcoding it breaks on the field change.
- Element-layer echo (optional): a corner theme counter 03/05 and a swatch row change state on the same integer beat, without any full-frame hit.
- 30f of still setup before the beats start: let the viewer see clearly "this is a list" before the beats begin.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| beat length | 18f (BEAT_LEN; changing it changes the BPM to match the track) | <12f the viewer cannot read the words and sees only color flashes; >26f the beat feel scatters into one-by-one showing |
| jump window | first 6f of the beat, ease-out exponent 3.2 | Window >10f or a gentle curve turns "jump" into "slide", and the metronome collapses into a scrolling list |
| beat count | 3-4 beats | 5+ beats, the viewer adapts to the rhythm and drifts; 1-2 beats cannot establish the "metronome" character |
| squash | vertical 1.14 to 0.96 to 1 / horizontal inverse 0.97 to 1.01 to 1 | Without it the capsule looks like a sticker changing color; >1.2 the bounce steals the color change's moment |
| background range | adjacent theme backgrounds must share lightness with different hues (all dark) | A lightness jump (dark to light) reads as a screen flash, not a reskin |
| setup / close | 30f still before; hold >=30f after the last beat | Without setup the first beat reads as a bug; cutting right at the last beat gives no "rest on the final color" confirmation |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- Division of labor with theme-switch-moves: that card is the ceremony of a single reskin (sweep / ripple, one change tells one story); this card uses multiple consecutive reskins as a beat. Use that card for a "dark mode feature", this card for "many personalities / many themes volume".
- **Strongly sound-dependent**: beats align with drum hits (change BEAT_LEN to match BPM). Without sound, the three channels jumping together reads as the interface glitching.
- Word list length >= beat count + 2. There must be unselected words padding the bottom of the list; stopping the last beat on the list's last row exposes "there is nothing below".
- Do not use "invert on integer beat" for the selected state: during the 6f jump, the new word turns black while still below the capsule, which reads as a mistake. The demo uses the capsule lens (cropped copy), where text color / font is decided by the geometric boundary, and color still follows the fractional tInBeat.
- Capsule width is hardcoded from the measured width of the selected word (re-measure when changing font / size), or text touches the edge or the capsule is half empty.
- Use system stacks for theme fonts: Chrome does not recognize `ui-rounded`, so the rounded style uses Arial Rounded MT Bold, and missing fonts fall back to sans serif.

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/beat-step-list-theme-cycle/
(BeatStepListThemeCycle.tsx)
Original source: bear-app 22.3-24.6s
