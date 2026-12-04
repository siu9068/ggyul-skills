---
id: interaction/segmented-thumb-hero
name: Segmented thumb hero
summary: A segmented control's thumb movement as the lead in a close-up. An oversized pill segmented control springs in, an outlined arrow cursor slides in from off-frame and presses, the white thumb slides 8f ease-out to the other segment, and the moment it arrives the new icon springs out while the old icon collapses.
use: Announcement shots for "mode switch / pick one of two" features (the demo's video-shotcraft "Prompt→Film", "Chat→Agent" style); a close-up approach where one UI micro-interaction carries a whole shot.
duration: "~3.5s (demo 110f: float in 18f + cursor 24f + click + slide 8f + icon pop + hold)"
energy: 3
tags: [interaction, segmented-control, micro-interaction, close-up, mode-switch]
---

> Energy: Medium (micro-interaction close-up, refined, not loud)

## Intent
When a product switches to a new mode, the usual approach is to swap the whole interface. This card does the
opposite: it enlarges the segmented control to 1080px wide for a close-up, and **the 8 frames of thumb movement
are the narrative**: "we went from A to B". There is no page context at all; the control is the stage. The causal
chain is complete: cursor slides in (someone arrived), then press + ripple (a decision was made), then thumb slides
(the world responds), then new icon pops (the new identity is established). None of the four beats can be dropped:
without the cursor the UI moves by itself, and without the icon pop the switch has no reward.

## Motion essentials
- Control close-up size 1080×220, springs in from 200px below (spring damping 14 / stiffness 120); a large shadow
  shrinks as it lands (24 to 12px).
- The cursor is an oversized outlined arrow (130px, white fill, ink outline): 24f Easing.out(cubic) slides from
  off-frame lower right onto the target segment; press scale 1 to 0.86 to 1 (3f down, 4f back).
- **thumb strictly 8f** Easing.out(cubic) (demo 52 to 60f), restoring the feel of the original footage; these 8f are
  the heartbeat of the shot, and every beat before and after serves it.
- The moment it arrives, two actions start on the same frame: the new icon pops out with overshoot on
  spring(damping 10, stiffness 220); the old icon collapses with 6f Easing.in and its width goes to zero in sync so
  the text reflows naturally.
- Click ripple: a 3px thin accent-colored ring spreads out and fades from the click point (the cursor tip) over 12f
  (Easing.out(quad)). The ripple confirms that the "press" happened; a click without a ripple reads as the cursor
  passing by.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Control size | 1080×220, thumb inset 16px | Shrunk to <600px wide it is no longer a close-up, and the thumb movement has no weight |
| thumb duration | 8f Easing.out(cubic) | >14f reads as a slow-motion demo video; <5f reads as a teleport, and the "slide" is gone |
| Cursor slide-in | 24f from off-frame, ease-out | linear or <14f reads as the cursor being thrown in; the start point must be off-frame |
| Press | scale 0.86 + ripple 12f | Sliding the thumb without a press breaks the causal chain and reads as autoplay |
| Icon pop | spring damping 10/stiffness 220 | damping <8 bounces three times and steals the thumb's scene; if the old icon does not collapse, the text gets pushed out of the control |
| Ending hold | new state still ≥30f | Cutting away immediately after the switch means the "new mode" is never seen clearly |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not
  production final values; validate against real assets on first production use.
- Division of labor with cursor-flyover: that card is the cursor clicking and pushing in within a full page (with
  context); this card takes the control out of the page for a background-free close-up. They can coexist in one
  film, but do not shoot both a page version and a close-up version of the same click.
- Collapse the icon by zeroing width, not just scale: scale alone leaves an empty slot, the text does not reflow, and
  a "ghost gap" appears inside the control (in the demo width and scale are driven in sync).
- Use with care on controls with more than two segments (3+): an 8f thumb slide across several segments is too fast
  to read where it stops, and lengthening it breaks the feel. This card works best with "pick one of two".
- The ripple ring needs a zIndex above the thumb and its center locked to the click point; if it follows the thumb it
  becomes the thumb's trail and the meaning is wrong.
- Swapping in production assets: just replace the segment labels/icons with real feature names, but the "new
  segment icon with an expression" (the smiling clapperboard in the demo) is half of the reward feeling; plain
  line icons will feel much flatter.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/segmented-thumb-hero/
(SegmentedThumbHero.tsx)
Original footage source: perplexity-promo 2.3-5s
