---
id: effects/radial-ripple-phone-chips
name: Radial ripple phone chips
summary: Four concentric circles on a warm sand background breathe out of phase like water ripples, the feed inside a central phone mockup auto-scrolls slowly, and white chips on both sides spring-pop in one after another and then float.
use: The "this is it" hold shot for a mobile product; intro sections with feature points laid out on both sides; product overview at the opening or closing.
duration: "about 5.6s (168f@30fps)"
energy: 1
tags: [effects, phone-mockup, concentric-ripple, chip-pop, product-hero]
---

> Energy: Low (quiet, breathing; the continuous rise and fall of the concentric circles keeps it from going dead)

## Intent
Use the fewest motions to put the phone dead center and make it "alive": the concentric circles carry the ambient breathing,
the in-screen auto-scroll proves "there is content running inside", and the chips on both sides name the features.
Each of the three motion layers is very slow on its own; only stacked together do they avoid looking static. This is the standard recipe for a product hold shot.

## Motion essentials
- Demo frame (look = sand, the phone shows the video-shotcraft shot library feed): laid out at native 1080p size (does not go through DesignStage upscaling),
  phone 430×900 fills 83% of frame height; a lens-engraved mark plus the video-shotcraft wordmark rises in the lower left after both chips settle, and the ending is a product poster
- 4 concentric circle layers (2240/1760/1280/840px, #dccbb4 to #f2eadf from dark to light, the outer two bleed off frame to fill it), each
  `scale 1 ± 0.06`, 1.5 sine cycles over the whole shot, adjacent layers offset by 1.7 rad in phase.
  The phase offset is what makes it read as "water ripples" rather than "the whole thing scaling"; each layer has a lit top edge plus a white hairline outer rim, and a soft warm-white glow at the center holds up the phone
- Phone: warm titanium metal frame 12px + black bezel 9px, 70px corner radius, Dynamic Island / side buttons / diagonal glass reflection, two layers of ground shadow;
  0-26f rises 90px from below with snappy easing, and the shadow tightens as it lands
- The screen holds a feed designed for the shot: large title + featured large card + 8 episode cards (geometric illustration cover / title / duration and show / listening progress),
  a persistent mini player bar at the bottom (progress advances at constant speed, waveform does deterministic light jitter), and a layer of screen-background fade under both the status bar and the player bar
- Feed `translateY 0→−560px`, window `t 0.08→0.98`, **constant speed, no easing**
- Chip pop: `springAt(t0, damping 13, stiffness 190)` drives scale 0.8 to 1 (one visible overshoot),
  while it moves 28px outward from the side of the phone with snappy easing, and opacity jumps to full in 5f; left chip starts at 37f, right chip at 67f
- After the pop, a `sin` float of ±8px (2 cycles over the whole shot), faded in by a 24f smooth ramp starting 18f after the pop.
  It does not start drifting the moment it lands

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Circle count/sizes | 4 layers 2240/1760/1280/840px (1080p) | 3 layers do not fill the frame; the outermost must bleed off frame, or it reads as a round color swatch |
| Breathing amplitude | scale 1±0.06, 1.5 cycles per shot | 0.06 is already the ceiling; at 0.1 it reads as a "pulse animation" rather than water ripples |
| Phase offset | 1.7 rad between adjacent layers | All in phase = the whole block grows and shrinks; only a 1.7 offset gives the illusion of a wave spreading out from the center |
| Phone shadow | close contact shadow 0 4px 10px + far shadow 0 40px 80px -20px + ambient shadow 0 90px 140px -40px (sand.shadow carries hue) | The shadow is the only evidence that the phone "floats on the waves"; remove it and it goes flat |
| Auto-scroll | translateY 0 to −560px, t 0.08 to 0.98 constant speed | Add ease and it immediately reads as "someone is swiping"; only constant speed reads as autoplay |
| Chip pop | spring damping 13 / stiffness 190, scale 0.8 to 1, 28px outward | The overshoot is the entire texture of "popping out"; damping >20 flattens it |
| Chip timing | left 37f / right 67f (1s apart) | Appearing together reads as two labels; staggering gives the rhythm of "saying them one by one" |
| Chip float | ±8px, 2 cycles, fades in over 24f starting 18f after pop | Amplitude above ~12px competes with the circles' breathing |
| Chip type size | 36px / 600 weight + 60px accent-color icon circle | At 1080p the chip is text to be read; do not go back to 12-20px sticker size |

## Known pitfalls
- Chips are positioned against the phone's outer edge with `right: 1920 − PX + CHIP_GAP` / `left: PX + PW + CHIP_GAP`;
  after changing phone width PW the chips on both sides follow automatically, but confirm that the outer edge of a long-text chip still stays inside the 96px safe margin
- The in-screen feed is placeholder content of fake entries; when swapping in real screenshots, the total height must
  be greater than "560px + screen height", or it scrolls to the end and shows blank
- The phone screen is only ~390px wide: keep episode card titles to ~18 characters and meta info `nowrap + ellipsis`, or wrapping will make the cards taller
- The concentric circles are stacked solid fills (not stroked rings); layers must be appended from largest to smallest,
  and if the order is reversed only the largest layer is visible
- ACCENT (the default sand terracotta #c4552d) applies to the in-screen covers / progress bar / play button and the chip icons;
  to reskin for a project brand color, change only this one variable

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/radial-ripple-phone-chips/
(RadialRipplePhoneChips.tsx)
