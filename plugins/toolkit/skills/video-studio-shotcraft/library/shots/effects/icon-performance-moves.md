---
id: effects/icon-performance-moves
name: Icon performance moves
summary: 'Icon performance: attention-bounce, an attention-seeking bounce (the icon jumps repeatedly with rising height, squashes on landing, and the camera is drawn in).'
use: Half-screen icon close-up sections; introducing a new feature.
duration: "156f (5.2s)"
energy: 2
tags: [effects, interaction, icon, bounce, squash-stretch, feature-intro]
---
> Energy: building, introductory

## Intent
The first batch of the icon animation category in the library: the icon is a performer shot up close by the camera, not a micro-interaction in a UI corner. attention-bounce is macOS Dock vocabulary. The video-shotcraft app icon in the Dock jumps in place 4 times, each higher than the last (0.35 to 1.2 times the icon height). Each landing squashes (last jump 1.2x wide, 0.8x tall) with ripple splash dots. Neighbor icons gradually lose focus, and on the highest jump the camera pushes in 8% toward it (drawn in). After it settles, it pops open the "New in Shotcraft" feature panel. This cuts "user attention" into the story.

## How
| Move | How | When to use |
|----|------|------|
| A attention-bounce | Projectile bounces (duration ∝ √height) with rising height + speed stretch in the air + 2f squash on landing + ripple splash dots; neighbors rack focus out of focus; on the peak jump the camera pushes in to scale 1.08; settling triggers the badge + spring-out panel | New feature intro: "look at me", then the camera looks at it, then it opens the panel |

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Icon size | 360-400px tall (half-screen close-up; demo icon 360) | Nobody sees a small corner icon perform; the performer must take center stage |
| Rising bounces | 4 jumps at 0.35 to 0.6 to 0.85 to 1.2 times icon height, airtime 14/18/22/26f (∝ √height) | Equal-height repeated jumps read as loading; rising height is "calling louder and louder"; airtime that does not change with height reads as weightless |
| Landing squash | 2f contact, squash amount rising 0.1 to 0.2 (last jump 1.2x wide, 0.8x tall), last jump settles with a damped cosine | No squash = no weight |
| Camera push | Last jump, 72-90f smooth push of 8%; neighbors defocus to 7px and desaturate 30% over 30-96f | The camera move acts out the viewer being "drawn in" |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. The parameters are a tuning starting point, not production-final, and must be re-verified against real footage on first real use.
- bell-swing-alert (bell swing) from the same batch was rejected without comment. Pivot-swing icon performances are of doubtful fit; for new icon performances, prefer bounce or burst types.
- The first version went out of frame (the peak of the last jump poked through the top). Calculate bounce height and top headroom in pixels first (demo: ground 960, icon 360, last jump apex 168px, about 119px after the 8% push-in).
- Sound: a "duk" on each landing with rising pitch, and a light "ding" when the panel pops.

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/icon-performance-moves/
(AttentionBounce.tsx)
