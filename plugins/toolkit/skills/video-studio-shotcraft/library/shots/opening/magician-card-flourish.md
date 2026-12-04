---
id: opening/magician-card-flourish
name: Magician card flourish
summary: On a midnight-blue dark field a blue starburst flashes for 0.3s (X-shaped needle beams rotating 90° + central glow with small radiating spikes), then a card is launched from the flash point, spins fast along an arc toward the lens with spin decaying as it nears, hard-freezes instantly (card height 86% of frame height), gets a light pulse + sheen sweep, and copy on the right reveals line by line.
use: Magic-style entrance for a single card, poster or cover (opening key visual, product card reveal); pure black dark field; a payoff beat that needs the ceremony of "conjuring it up".
duration: "156f (flash 0.3s + flight 1.6s + freeze/sweep/copy reveal + hold 3.3s; whole segment 5.2s)"
energy: 5
tags: [ui-entrance, effects]
---

## Intent
A magician flicking a card: a blue starburst flashes, and the card seems conjured out of the light. It launches from very far away at the frame center (visually a small dot), spins at high speed along an arc toward the lens, and hard-freezes the instant it reaches center into a near full-frame display. Three critical points for the magic feel:
**Flash first**: the light is the ceremony of the "conjuring", 0.3s, short and crisp.
**Launch rhythm**: slow wind-up at takeoff, then a sudden kick of acceleration, then a decelerating arc on arrival (slow-in, burst, decelerating arc).
**Freeze means still**: no deceleration tail, no rebound; 13 full spins guarantee the freeze lands exactly face-on.

## Motion essentials
- Opening starburst (the final form, converged round by round on the user's reference image IMG_2505):
  - X-shaped **diagonal** needle beams (starting at -38°/52°). During the flash the whole thing **rotates 90° dynamically** (easeInOut). Long axis 840 / short axis 420 (2:1 ratio).
  - The beams are pure saturated blue (#3f9bff to #2277f2 along the full length; white only in the root 5%). Each axis has three layers: a wide blurred glow envelope + a bright main beam + an overexposed thin core.
  - The center is **not a white ball**: a tiny bright point (26px) + a blue glow halo (140px) + a ring of 10 short radiating spikes alternating long and short (rotating slowly opposite to the starburst).
  - Rhythm: brighten 2.5f, small flicker, collapse; done in 9f (0.3s).
- Launch flight: flash point = landing point (left third of the frame, cx=700). It starts very far away (scale≈0.11) with true perspective scale=F/(F+z) (z 14000 to 0). The travel curve is slow-in (6% of distance in the first 14% of time), then a slope jump for the launch, then easeOut(cubic) deceleration. A single sine arch swings it out toward the upper right (passing where the copy will later sit) and back to the landing point. During flight the card carries a ring of blue glow, dragged into a light trail by motion blur.
- Spin: 13 full turns about the card's diagonal axis. The first 40% of travel is near-constant and very fast; over the last 60% the angular velocity decays as a 2.4 power (the closer to the lens, the slower). Whole turns guarantee the freeze is face-on.
- Freeze: at f=57 (TAKEOFF+48) everything freezes, card height ≈86% of frame height. At the moment of landing, a blue light pulse in the card's shape expands from the card edge and fades (22f). The backlight behind the card and the stage key light come up together (the stage is dimmed during the flash so the starburst is the only light source).
- Sweep: 8f after the freeze settles, a diagonal sheen band sweeps left to right once (screen blend, clipped to the rounded corners).
- Card face: a dark navy video-shotcraft "Launch Film" premiere ticket. Brand row (logo + lowercase wordmark). The video-shotcraft logo in the center sits on concentric thin rings + crossing needle lines (the opening starburst "stays on the card"; rings and needle lines start at the logo's outer edge and do not pass through the viewfinder opening). A 58px large title (≈100px after the freeze). A mono ticket-stub row. A holographic foil layer under the logo in the emblem area shifts hue with the spin angle (flowing light in flight, frozen at the freeze). The center of the card back is also the logo.
- Copy on the right (after the freeze): kicker NOW SHOWING letterspacing tightens at 63f, then the 132px title "Craft / the shot." rises in two lines at 67/74f, then the 36px subline "Cinematic product videos, crafted by your agent." word by word at 86f.
- The card is laid out at freeze size (x1.72) and rasterized with CSS zoom; the flight only scales down. Text is sharp on the freeze frame (Q2).

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Flash duration | 9f (0.3s, an exact value set by the user; shortened round by round from 1.5s to 0.8s to 0.5s) | The light is the ceremony, not the star; >15f steals the card's scene |
| Starburst rotation | Rotates 90° dynamically during the flash (ruling: a static angle was rejected with "didn't see any rotation") | The rotation must be visible frame to frame; >120° reads as a propeller |
| Beam color | Pure saturated blue along the full length | A white segment that is too long or a falloff that is too fast was rejected as "not faithful enough"; grayish cyan-blue was rejected with "it should be blue" |
| Center | Small bright point + glow + radiating short spikes | **A white sphere was rejected.** The center is an optical glow, not a solid ball |
| Launch curve | slow-in 14%, burst, decelerating arc | Straight constant speed or pure easeOut has no wind-up of a "launch" |
| Spin decay | 2.4-power deceleration over the last 60% of travel | Constant to the end was rejected with "it should decay with distance as it nears the lens"; whole turns = the guarantee of a face-on freeze |
| Freeze size | Card height 86% of frame height (right side left for copy) | The first 1.0x version was rejected with "closer and bigger, basically near the top and bottom edges"; a single centered card with no copy can go back to 94% |
| Hard freeze | Everything frozen, zero rebound | Magic feel = instant stillness; a rebound reads as a physics toy |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not a production-final setting. Verify against real footage on first real use.
- **Light effect quality ruling chain** (a global method this card contributed): geometric color blocks were rejected as "cheap effects", then redone with optical realism, then game-like + realistic, then converged in one round once the user gave a reference image. Quality feedback loses a lot in words; **ask the user to drop a reference image proactively**.
- Engineering pitfall: thin needle beams **cannot go inside CameraMotionBlur**. Blur sampling splits the rotation into striped duplicates (a hidden source of the "cheap feel"). Render the flash layer independently of motion blur.
- Engineering pitfall: the starburst SVG viewBox must be >= beam length + rotation sweep radius, or the ends get clipped to straight edges.
- Split with card-flip-reveal / deck-deal-flyin: those two are multi-card rhythm pieces of flipping and dealing. This card is the single-card "conjuring" ceremony, one card at a time.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/magician-card-flourish/
(MagicianCardFlourish.tsx)
Source footage: none (custom-built from the user's spoken description, converged over several rounds)
