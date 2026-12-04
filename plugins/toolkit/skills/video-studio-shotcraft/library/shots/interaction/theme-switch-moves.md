---
id: interaction/theme-switch-moves
name: Theme switch moves
summary: Two forms of theme switching. theme-sweep, a diagonal sweep (the skin changes in place wherever the boundary passes), and palette-ripple, a combo form (a ⌘K panel shrinks to a point and a ripple spreads from that point to change the skin).
use: Narrative segments for dark mode or theme features, where the same UI "changes color before your eyes" rather than cutting to a new scene.
duration: "A 140f (4.7s) / B 156f (5.2s)"
energy: 4
tags: [interaction, dark-mode, theme, sweep, ripple, command-palette]
---

> Energy: A medium / B medium-high (the combo form has a complete causal chain)

## Intent
Two ways to shoot a light/dark mode switch. A (common at Notion/Figma/Linear): a 15° diagonal boundary band with a
bright line sweeps across the whole frame (in the demo it sweeps from the right side, where the toggle is, to the
left), and wherever the boundary passes, light changes to dark **in place**, so the same layout shows both themes
for a moment. What the viewer sees is "the same UI changing skin", not a transition.
B (combo variant): type "dark" into a ⌘K panel and press enter, the panel shrinks to a bright point, and a dark
ripple spreads **from that point** across the whole UI, so the causal chain "a command triggers the skin change" is
complete and readable.
The crux of the combo: the ripple center must be the panel's shrink point, and its start frame must be the frame the
shrink completes.

## Choosing between the two forms
| Form | How | Use |
|----|------|------|
| A theme-sweep-toggle | Close-up of the day/night toggle in the top bar (zoom 2.0): the pointer presses, the knob springs over to the moon (the sun retracts its rays and grows a crescent), then the dark world sweeps from the toggle side with a clip-path polygon 15° diagonal edge (64f, bezier(.3,0,.35,1)), while the camera pulls out over 30f to the wide shot; boundary = terminator line: white-hot core line + a sunset orange twilight band on the bright side that widens with speed + a cool blue glow on the night side; after the sweep "the lights come on" (today pill / now line / window rim light light up in order) to confirm it | Direct showcase of a theme feature |
| B palette-theme-ripple | Panel springs down, then typing letter by letter at a human rhythm, then on enter the panel shrinks like a CRT power-off (first squashed vertically into a bright line, then collapsed horizontally into a bright point) + the bright point and a horizontal afterglow stay pinned for 5f, then a circular clip radius 6 to 1260px spreads with strong ease-out, 3px white-hot ring + coral outer glow / white inner glow + an echo ring 4f later; the dark version confirms with 1.035 to 1, and the camera exhales and pulls back with it | Highlight segment linking a command palette with themes |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Making the dark version | Hand-map the palette key by key (bg/card/border each get their own dark value) | Dark versions made by filter inversion are wrong (images/avatars all inverted) |
| A diagonal overscan | Compute the polygon with the diagonal extended 400px outside world coordinates, with the end point past the lower-left corner | Without overscan, a light triangle is left in the corner |
| A causality | The sweep starts right next to the toggle, and the boundary passes the toggle ~6f after the press; the camera pulls out from the toggle close-up | If the boundary appears from far away or 10f+ late, it does not read as "this toggle caused it" |
| A poster frame | The camera reaches the wide shot (40f) before the terminator line crosses the center (~44-50f) | Pull out too late and the wide shot never shows day and night on screen together; all that remains is the close-up |
| A confirm | After the sweep, lights that only exist at night come on in order (today pill / now line / window rim light) | More meaningful than scale 0.99; do not add a full-screen white flash on top |
| B causal pinning | The bright point hangs at the shrink point for 5f (+ horizontal afterglow); ripple center = that point's coordinates, start frame = the frame the bright point ends | A misplaced center or wrong frame breaks the "command to skin change" causality (the combo crux) |
| B ripple radius | final value ≈ distance from center to the farthest corner × 1.1 (demo 1260px) | Too large a final value (such as 2000+) makes the front of the curve flash by, and the circle is unreadable |
| B light layer | Conditionally unmounted after the sweep completes | Prerequisite for true stillness |

## Known pitfalls
- The demo was tuned on video-shotcraft UI designed for the shot (A, launch-week production schedule / B, sample
  film gallery). The parameters are a tuning starting point, not production final values; validate against real
  assets on first production use.
- The two layout versions must match pixel for pixel. Any layout difference reads as "switching to another page",
  and the technique fails.
- Production on real pages: take real screenshots of the light and dark versions separately (Q1); do not fake a dark
  version with a filter.
- At most 1 theme switch per film: it is feature narrative, not a transition, and switching repeatedly reads as a demo
  accident.
- Sound: A, one long whoosh for the sweep; B, one confirm sound on enter + a whoosh as the ripple spreads (S4, foley
  preferred).

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/theme-switch-moves/
(PaletteThemeRipple.tsx / ThemeSweepToggle.tsx)
