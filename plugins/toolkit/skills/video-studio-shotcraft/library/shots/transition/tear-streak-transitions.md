---
id: transition/tear-streak-transitions
name: Tear streak transitions
summary: Tear transition. glitch-displace noise tear (a hard cut hidden inside 16 horizontal strips jittering out of alignment), a strip-level tear with digital glitch semantics.
use: High-energy page changes with digital glitch or break semantics; a strip-level tear that keeps page integrity intact while pushing energy to the max.
duration: "prior state >=40f + tear 16-24f + ending >=40f, about 4.5s (135f)"
energy: 5
tags: [transition, effects, glitch, tear, strips]
---

## Intent
This card handles **strip-level tearing**: the page is cut into horizontal strips moving at high speed, but each strip's content stays whole. This is a taste boundary drawn by repeated rulings: fragment-based transitions were rejected three times in a row (doom-melt vertical strips falling, pixel-dissolve blocks flipping to black, facade-block bricks flying were all eliminated), while strip-based ones passed. Fragments read as "the page is being destroyed"; strips read as "the page is moving at high speed", keeping integrity while pushing energy to the max. Horizontal tear: strips jitter left and right out of alignment + two-color silhouette ghosts (a restrained RGB split: two single-color silhouettes of the same page content, using only the frame's two accent colors, offset ±12px). It fits system glitch or instant jump semantics; the demo uses it for the state jump of "release console goes from Rolling out 99% to is live".

## Style selection
| Style | How | Use |
|----|------|------|
| A glitch-displace | 16 horizontal strips of unequal height (outer clip + inner full page translateY aligned). Each strip's translateX is driven by the library hash h(i*31+f*7) jittering ±70px, with two-color silhouette ghosts + scan bright lines layered on. Hard cut to page B at 54f during full-amplitude jitter, then 6f more of jitter until settling at 60f | Glitch/break semantics; state jumps (going live, switching versions); a violent page change before a climax |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Jitter amplitude | ±70px, energy split by strip (about 20% still / 30% full amplitude / the rest light tremor), displacement passed through exponent 0.6 to push toward the extremes; a full page underneath prevents showing gaps | On peak frames the strip offset must be obvious to the eye; ±12px level cannot be read as a tear; everyone jittering at the same amplitude looks like water ripples |
| Envelope | 44-47f out-cubic rush up, plateau, 54-60f linear decay | Impact ruling: spread with out-cubic, decay linear |
| Ghost | ±12px two-color silhouette (single accent-color copy of the page content, screen blend, offset along with its strip, only on strips with large offsets) | Without ghosts it's just jitter, not glitch; silhouettes draw content only, not background, so they don't go gray on a dark scene |
| Cut edge / scan lines | On strips offset >25px, a 1.5px bright line on the top edge and a 3px dark gradient on the bottom edge; each frame 2 full-width scan bright lines at random heights | Bright edges on every strip read as ruled notebook paper; only give them to heavily torn strips |
| Cut point cover | 54f exposure 1.28 / 55f 1.12 + full-screen 1.6% impact scale-up returning over 6f; at 30-31f two thin strips ±12px as a foreshadow | The foreshadow is anticipation: viewers first "sense something is off", then the tear |
| Mask removal | From 60f strips, ghosts, scan lines and filters are all conditionally unmounted, outputting bare B | opacity 0 does not count as removal; leftover filters ruin true stillness |
| Ending | 75f (aftermath 40f: region grid teal wave, counting, metrics rising + hold 35f) | R1; the aftermath stays in the page content layer, with no more tear elements |

## Known pitfalls
- The demo was tuned on a procedurally drawn dark-scene console page (midnight look). The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets. On light-background pages, switch the silhouette ghosts to multiply to make them visible.
- **Strips, not fragments**: all later techniques of this kind are done as strips. Each horizontal strip stays whole, and never breaks into blocks, bricks or independently falling pieces (the three-rejection ruling, see Intent).
- High-energy transition; watch the energy budget when it shares a video with the whip-pan/crash family. High-energy transitions crowded together dilute each other.
- The hard cut is hidden inside full-amplitude jitter (cut at 54f, settle at 60f). A cut exposed on a still frame loses the glitch's cover.
- Strip pages must carry their own opaque background (gradient + dot grid); vignette and grain are drawn only once on the top layer. Transparent strips double-expose with the full page underneath, and a vignette offset along with the strips gives it away.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/tear-streak-transitions/
(GlitchDisplace.tsx)
