---
id: effects/glow-flyline-moves
name: Glow orb and flyline moves
summary: 'Three dark-scene moves with glow orbs and flylines: glow-orb-ambient as an ambient orb bed, flyline-arc as a connecting flyline, and orb-flyline-relay as a same-frame resonant combination of the two.'
use: 'Atmosphere and data storytelling for the single dark section of a film: A for an ambient bed, B to show data flow direction, C when the background should answer the foreground; a Linear website feel.'
duration: "A 170f (~5.7s) / B 140f (~4.7s) / C 165f (5.5s)"
energy: 4
tags: [effects, data, glow, flyline, dark-scene, ambient]
---
> Energy: A low (ambient-bed level) / B medium / C medium-high

## Intent
This is the first card in the library that lives entirely in a **dark scene**. Read the "brightening is invisible on a white background" ruling in reverse: to play with light, go dark first. A is the breathing of space: three large orbs drift organically on a dark background and swim behind a central frosted glass card, their color tinting the card through the glass, and the card edge glows as the nearest orb approaches, so the background is no longer dead. B is the verb of data: a glowing arc "fires" from card A to card B, a bright head leads with a fading tail, the landing outline pulses and lights up, and the link between metrics has a direction for the first time. C welds A and B: on the flyline landing frame, the nearby orb surges brighter for one beat on the same frame. The ambient layer and the event layer **resonate on the same frame** and answer each other instead of each doing its own thing (the make-or-break point of the combination: split the resonance frame and it degrades into two cards side by side).

## Choosing among the three moves
| Move | How | When to use |
|----|------|------|
| A glow-orb-ambient | Three 760-1200px multi-stop radial gradient orbs (screen blending, no real-time blur), double-sine drift; a central 1100×600 frosted glass card (backdrop blur + saturation boost) lets the orb color show through; the card edge glow is driven by the max of orb-distance weights [240,760]px to [1,0], plus a directional rim light toward the dominant orb | Ambient bed for dark sections; a card that breathes |
| B flyline-arc | A darkened dashboard as the base; a hand-written card-center to card-center bezier sampled in 100 segments, growing over 22f out-cubic; a light head plus comet tail conditionally mounted to lead; segment opacity fades by distance from the head and evens out over 10f on arrival; the start anchor lights up and the landing node stays; the landing card outline pulses with an impact ring; can relay | Data flow / metric relationships; dashboard storytelling |
| C orb-flyline-relay | A+B welded: three glass nodes, each with its own orb behind it; the orb surge and node lighting share the landing-frame constant, brightening to 1+1.6×surge and scaling up 12%, rising over 5f and fading over 15f; after arriving, the flyline dissolves into a fine dotted line | Dark-scene highlight sections; a three-stop relay finish |

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| A orbs | Tide teal / deep-sea blue / coral, peaks 0.55/0.5/0.42; drift amplitude 280-300px, periods 96-150f, staggered and unequal | Drift with the same period reads as the whole thing swaying, not "organic" |
| A glass card | backdrop blur 44px + saturate 1.5; ancestors must not have filter / opacity<1 | When an ancestor becomes the backdrop root, the orbs are not visible through the glass (put the entrance fade-in on the glass layer itself) |
| A card edge glow | box-shadow 0 to 90px in the dominant orb color at 0.32 + 1.5px directional gradient rim light | Without the glow, the orbs and the card do not acknowledge each other |
| A settle | 115-145f out-sine settle and freeze (amplitude 60/π, starting slope = 1 so velocity is continuous), last 25f truly still | A hard stop on one frame reads as frozen; an eased settle is what gives true stillness |
| B line body | Dark version (demo): white core 3.5px butt segments + two indigo glow layers at 7px/18px; light version: white line 4.5px + 9px dark underlay | On a light background, a white line with no underlay simply disappears (ruling); round caps on segments stack into beads along the fading tail |
| B light head | White dot r7 + r40 halo + 9-point comet tail, conditionally mounted during growth only | opacity at 0 does not count as unmounting, and it never becomes truly still |
| B pulse | Outline spread out-cubic 6f / fade 12f to a residual 0.25; the dark version brightens (accent-color outline + outer glow + very faint card-face lift) + 14f impact ring; fully still after f86 | No brightening on white backgrounds; the light version uses a 0.16 darkening overlay instead |
| C resonance | Surge starts on the landing frame (same constants LIT_B / LIT_C); node lights to 1 over 8f + outline pulse residual 0.35 + 20f impact ring | Off by more than 2f and the resonance does not read as "answering" |
| C timeline | Actions end before f98, orbs settle and freeze over 110-140f, last 25f truly still | The ambient layer freezes last; the event layer wraps up first |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. The parameters are a tuning starting point, not production-final, and must be re-verified against real footage on first real use.
- Switching between a dark section and the paper-and-ink light main look is costly. Keep at most 1 dark section per film, and cushion the way in and out with the hidden-cut family from shot-transitions. Do not hard-cut between light and dark.
- At the end, orb drift **must** ease to a stop before freezing. Clamping a constant-speed drift is a visible sudden brake (A move out-sine settle ruling).
- Production brand-color version: use a brand color pair for the orbs (for example blue-violet). The grayscale parameters only guarantee the lightness relationships; the hue contrast needs retuning.
- When B relays 3 or more lines, switch to C. Pure flylines fired in a row read as a big-screen dashboard template; the resonance is what gives it an author's touch.
- Sound: a light tick on each B/C landing, A is silent (sound-design §4.5).

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/glow-flyline-moves/
(FlylineArc.tsx / GlowOrbAmbient.tsx / OrbFlylineRelay.tsx)
