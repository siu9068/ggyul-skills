---
id: rhythm/beat-cut-moves
name: "Beat cut moves"
summary: "Hard cuts used as a rhythm instrument. Flash-freeze burst: three white flashes, each hard-cutting to a different crop of the same frame (wide, card, close-up); after the shutter afterglow settles, it holds on the close-up to close."
use: "Highlight sections that turn the \"cut\" itself into a drum hit; award-ceremony burst-shot ceremony, crowning a key piece of information."
duration: "140f total, about 4.7s (live footage 30f + three flashes + hold 70f)"
energy: 5
tags: [transition, hard-cut, flash, freeze-frame, rhythm, beat-sync]
---

## Intent
The library's rhythm vocabulary has only covered rate within "a single motion" (speed-ramp-freeze freezes and unfreezes within the same take) and "how long to hold after settling" (the R-series breathing rulings). Nothing covered **how to arrange cut points across multiple shots**. This card fills that gap: hard cuts with no transition at all, where the spacing between cut points is itself the score. Three white flashes with tightening gaps (22f to 18f) read as a shutter burst (A). This does not conflict with the R series: R governs the hold after settling, this card governs cut-point layout, and the cut sequence must be followed by a sufficient hold to give the breathing back. Note this is a deliberate exception: the rhythm-preference rulings are one-way "slow down", and the harder the cut sequence hits, the longer the hold after it must be compared with usual.

## Style options
| Style | How | When to use |
|----|------|------|
| A paparazzi-flash burst freeze | Three white flashes each hard-cut to a different crop of the same footage (wide, card close-up, "Take 1" close-up); before each flash a focus frame locks onto the next crop; shutter afterglow settles; the third flash holds on the close-up to close (demo: video-shotcraft "Shot of the Year" award card, backdrop tiled with the video-shotcraft mark / wordmark) | Ceremony for a highlight moment: award burst shots, crowning a key number / key sentence |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| three flash cut points | 30/52/70 (gaps tighten 22f to 18f); before the flashes, 30f of slow push on "live footage" (small flashes from other cameras on the backdrop) to set off the post-flash freezes | Before the flashes it must be alive; three flashes on dead footage throughout do not read as "freeze" |
| white flash layer | each flash opacity 0.95 to 0 over a 4f ease-out decay; flash frames get ±2px seed-hashed full-screen shake | Starting at 0.95 is what gives the flashbulb pop; decay >6f becomes a soft-light transition and loses the shutter feel |
| shutter afterglow | cut-in view scale 1.03 to 1 over 6f ease-out settle + -16px drop back to zero | The afterglow is "it shook a little from being shot"; without it the three flashes read as slideshow page turns |
| three crops | same frame, change the CSS zoom focus: 1.0 wide / 1.6 card / 2.8 close-up ("Take 1") | Closing in step by step has narrative direction; out of order (close-up, wide, close-up) reads as a bad edit; do not let crop edges cut through half a line of text |
| focus prep | 8f before the next flash, the focus frame contracts from 1.3x to the next crop's area (projected to screen coordinates), turning champagne color to lock 3f before the flash | This is the "prep beat": the viewer knows in advance where the next shot will be, so the flash feels like a shutter being pressed |
| final close | after the third flash, close-up hold 70f, only a very slow 1 to 1.015 push-in + HUD "SAVED" fade-in | The three flashes are heavy hits; the hold should be more than twice the usual; a freeze is a photo, add no in-frame motion |

## Known pitfalls
- **The demo was tuned on grayscale/placeholder footage. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.**
- **Strongly sound-dependent** technique: cut points must be pinned to beats in the audio track, with one shutter click per flash. Without sound, only jumpy visuals remain. Pin frames per sound-design.md §4.5 relative to the shot start, not absolute frames.
- The three crops must be "the same frame closing in step by step", not three unrelated frames. The viewer must recognize the subject throughout the burst; do not use this style for cross-product or cross-scene footage.
- Cut sequence at most once per film (P4 restraint principle): this is the loudest hit in the film, and a second occurrence wastes the first.
- The rhythm-preference rulings are one-way "slow down"; this card is a deliberate exception. The hold after the cuts (70f) is a floor, not a suggestion; err longer.
- A true hard cut = render the corresponding view when frame falls in the range, with no transition frames at all. Slip in a 2f crossfade and it is no longer a hard cut; the beat feel blurs immediately.

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/beat-cut-moves/
(PaparazziFlash.tsx)
