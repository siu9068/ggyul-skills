---
id: effects/light-play-moves
name: Light play moves
summary: 'Two light moves: spotlight-sweep, a spotlight that sweeps across text, and sheen, a single sweep of highlight.'
use: 'Treating light as another brush stroke (sweep / wipe): revealing a title in a dark scene (A), crowning the hero card (B).'
duration: "A 170f ~5.7s / B 150f ~5s"
energy: 3
tags: [effects, typography, light, spotlight, sheen, dark-scene]
---
> Energy: A medium / B low

## Intent
Until now, "light" in the library had only one technique, the spot hit in spotlight-hero-card. These two moves turn light into a system, with two brush strokes and two jobs. A is the **sweep**: a title that is almost invisible in a dark scene is swept bright by a swinging cone of light, lighting up wherever the light goes. The difference from spotlight-hero-card is that card lights a card, this one sweeps text. B is the **wipe**: a 45° highlight band slowly sweeps once across a dark-ink hero card, clipped by its rounded corners, a silent crowning.
Everything is on a dark background or a dark hero. The ruling that **brightening is invisible on a white background** is the foundation of this whole card.

## Choosing between the two moves
| Move | How | When to use |
|----|------|------|
| A spotlight-sweep | Two layers of the same text: a dark version always at 0.07, and a bright version with a radial mask that follows the light spot; a pendulum follow-spot swings two and a half round trips, damps, and stops at center; an iris opens to full brightness and holds (demo title "Craft the shot.", ending on the video-shotcraft wordmark) | Opening reveal of a big title in a dark scene |
| B sheen-sweep | As the dark-ink card (demo: titanium-black metal card etched with the single-color video-shotcraft logo and wordmark) turns toward the light source, a 115° highlight band sweeps once, clipped by overflow hidden rounded corners | One crowning during the hero card's still section |

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| A contrast | Dark version 0.07 vs full brightness 1.0; the demo uses warm white #f8efe2 serif text on a wine-black velvet curtain (#1a0a0d to #070203), and the curtain itself is only lit inside the light spot | Contrast is everything in this move; above 0.15 for the dark version there is no "lighting up" |
| A light spot | ellipse 360px (hard core + long soft edge), pendulum: x = 960+600·sin θ·env, θ starts at −π/2 (far left), period 50f, runs 2.25 periods to f121; y follows a downward-curving arc (center lowest by 44px); env eases smoothly to 0 after the first round trip, and x and velocity both reach zero at f121 (pure sin would brake suddenly at center where it is fastest); on switch-on, two tungsten warm-up flickers at 4-10f | At f121-141 the iris opens from 360 to 1080px to full brightness (out-cubic), and the light cone linearly settles into a soft top light (spread/fade decoupling ruling) |
| B highlight band | Width 2× card width, 115° gradient: wide soft light 0.14 + narrow bright core 0.5 (warm white, screen), one swift sweep over 58-90f; in the same span the card rotateY 21° to 14° (turning toward the light = the physical motivation for the sweep); under the band, the brushed texture and a bright copy of the etched text are revealed by the same mask | A 0.5 core is loud enough on titanium black without smearing; two-sided clamp + conditional mounting guarantee a single sweep |
| Unmounting | The sweep (B) is conditionally mounted and unmounted right after sweeping; A's light cone settles into a permanent soft top light | A leftover layer at opacity 0 is still composited every frame; unmount light layers that are not in use |
| Ending | A ~30f / B ~55f hold; during the hold only very slow motion remains (A: floating dust and top-light breathing; B: the card turns another 1.5° in rotateY) | No handheld shake (Q3) |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. The parameters are a tuning starting point, not production-final, and must be re-verified against real footage on first real use.
- **At most 2 light effects in the whole film**. Light is the fastest technique to cheapen a piece; a flash on every card equals a cheap template.
- B passed on a high-bar retry: the old rejection (2026-07-13 ruling) was about the implementation at the time not looking good, not about the approach being unworkable. The four constraints = single spot + hero + rounded clip + single sweep. Breaking any one of them puts it back in rejected territory.
- A dark background is the foundation: both moves depend on a dark background or dark hero. For light effects on a white background, skip this card.
- A and spotlight-hero-card are an either/or within one film; both use "spotlight" vocabulary.

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/light-play-moves/
(SheenSweepRetry.tsx / SpotlightSweepReveal.tsx)
