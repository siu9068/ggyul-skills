---
id: interaction/autolayout-gap-dial
name: Autolayout gap dial
summary: A gap dial drives the layout. A row of link blocks has a selection outline and gap measurement callouts; the badge number ticks frame by frame, the blocks are pushed apart by the parameter in real time, then spring back into place. It visualizes "parameter-driven layout".
use: Selling-point shots for design tools or low-code products where "change one number and the UI follows"; category language that dresses the shot in design-tool semantics.
duration: "~5s (150f: selection entrance + 10f anticipation pull-in + 34f loosen + 20f breath-hold + spring return + settle hold)"
energy: 3
tags: [interaction, design-tool, parameter-driven, spring, measurement, ui]
---

> Energy: Medium (tool-rational type; the payoff is the locked sync between the number and the displacement)

## Intent
"Change the parameter, the UI changes" is the core promise of a design tool, but it is usually
shot as a before/after cut of "click the panel, then cut to the result", which removes the cause and effect.
This card shoots the cause and effect as one continuous shot: the gap badge number ticks frame by frame,
the link blocks are pushed apart **on the same frame**, and the measurement line stretches in real time.
The number is the reins and the layout is the horse. The selection outline, 8 handles and gap callouts
are all native design-tool language, so viewers recognize "someone is tuning a parameter in a tool"
at a glance. The return trip deliberately uses an underdamped spring overshoot (it shrinks tighter
than the starting point, then settles), which turns "back into place" into an elastic ending.
Division of labor with type-and-filter: that card is search causality ("type input, the list converges");
this card is parameter causality ("turn a value, the geometry rearranges").

## Motion essentials
- **One gap parameter controls everything**: block positions are recomputed from gap (the whole row stays
  centered), measurement line width = gap, the badge is pinned to the gap center, and the large readout and
  dial ruler at the top all derive from the same value. Locked sync is the entire persuasive force of this card.
- Parameter curve: first an anticipation pull-in 12 to 6 (10f swift, "pull back, then shoot out"); the outbound
  leg 6 to 104 runs 34f swift (asymmetric in-out: a slightly fast start, a very soft landing); 20f breath-hold;
  the return uses spring(damping 9, stiffness 80, mass 1.1) and deliberately overshoots below the start, then
  settles (the overshoot segment is compressed ×0.45: 104 to about 7, then back to 12; gap is never negative).
- The readout is the lead: a 196px light-weight tabular number at the top + px unit + a 760px dial ruler (ticks
  scroll horizontally past a center gold needle as gap changes). While dialing, the readout turns from white
  to measurement gold (with ~6f of residual warmth), then fades back to white after release and settling. Values
  are displayed in steps of 2, and each tick has a scale pulse 1+0.06·|sin| × speed threshold.
- Navigation blocks get horizontal motion blur from their own speed (block speed = (i−2)·dgap/dt, the outer
  blocks have the longest trails); 0 when still.
- The selection outline springs in from 26px outside; the 8 handles pop out staggered by 1.2f; the overall row
  size is shown live next to the layer name. Gap callout = dashed extension lines ×2 + measurement line with end
  ticks + following badge, rising in staggered order.
- Demo art: graphite dark field, two semantic colors, selection white + measurement gold (the only colored thing
  on screen is the number being dialed); the camera pushes in very slowly by 2.5% over the whole segment.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| gap range | 12 to 104px (original footage 20 to 24; the demo enlarged it per ruling) | The original range is almost imperceptible to the eye. Perceptibility ruling: if you cannot see it, enlarge it into an extreme version; in production use at least 4-5x travel |
| Anticipation | 12 to 6, 10f swift | Pulling in before releasing charges the main action; a pull-in >30% reads as the number jittering |
| Outbound duration | 34f swift | Too fast reads as a twitch; slower than 60f loosens the binding between number ticks and displacement |
| Breath-hold | 20f | Lets the viewer read the "loosest" frame; <12f and the peak is missed |
| Return spring | damping 9, overshoots below the start then settles (overshoot segment ×0.45, tightest about 7px) | The overshoot is where the "release and spring back" feel comes from; damping ≥13 drops straight in, which is a waste |
| Number step | step 2 + tick scale pulse 0.06 × speed threshold | Ticking by 1 is too granular and reads as a stopwatch; the step gives the grainy feel of a "dial click" |
| Motion blur | horizontal stdDeviation = min(9, \|block speed\|×0.5) | Only appears during dialing; always-on makes the block text hard to read |
| Callout geometry | extension lines 58px, measurement line pinned to block bottom +74px, badge pinned to gap center | Callouts must be recomputed live with gap; any lag anywhere breaks the illusion |
| Block width | unequal widths (252/206/278/268/220, height 120) | Equal widths read as a diagram; only unequal widths look like a real nav |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not
  production final values; validate against real assets on first production use.
- Number and displacement must share a source and a frame: the badge value and block coordinates both derive
  from the same gap. If they are animated separately, even 1f apart, the trust in "parameter-driven" breaks.
- In the demo, the large top readout + dial ruler share source and frame with the layout. In production, if the
  frame already contains a real tool panel (an inspector number field), delete the large readout; do not report
  the number twice.
- Same-family extensions: gap is only one dimension; radius/padding/rotation can swap in with the same grammar.
  But dial only one parameter per shot; two or more reads as random tweaking.
- The selection outline + handles borrow "design-tool semantics" (native to figma/framer). Use with care in
  films for non-design-tool audiences: if they cannot read the selection, all that is left is blocks moving.
- Sound: one very light tick per badge step (dial click), one pop when the spring return settles; tick density
  follows the step.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/autolayout-gap-dial/
(AutolayoutGapDial.tsx)
Original footage source: framer-ai 4.5-5.5s
