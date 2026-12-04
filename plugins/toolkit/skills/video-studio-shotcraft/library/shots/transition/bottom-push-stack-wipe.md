---
id: transition/bottom-push-stack-wipe
name: Bottom push stack wipe
summary: Chapter change by pushing up from the bottom edge. The new scene, background color and all, slides up full screen and physically pushes the old scene out of frame. Several chapters push in a row, each with its own saturated background color, and content stays pinned to its own colored coordinate space and moves with it.
use: Chapter skeleton for multi-chapter product videos (one selling point and one background color per chapter); section changes that need a page-turning rhythm through the whole video.
duration: "demo three pushes 170f (~5.7s); single push 26f plus in-chapter hold ~1.2s"
energy: 3
tags: [transition, push, chapter-change, color-blocking, skeleton]
---

## Intent
wipe-transitions has one boundary sweeping across while neither the old nor the new page moves. page-turn splits the old page open like double doors and slides it out. This card is a third physical behavior: **the new chapter pushes the old chapter out**. The two screens are in rigid contact and move at the same speed in the same direction, like a vending machine stack being pressed down. The vital point is that the whole screen moves including the background color: background color, window card and decorative bars are welded into one solid block that pushes in from the bottom edge, so the viewer reads "a different world" and not "a different card". A heavy ease-out (fast in, slow stop) gives the push a "clunk" as it lands. A 40px seam shadow on the top edge is the evidence that the two screens are in physical contact. With three chapters pushed in a row and fully saturated background colors, the chapter change itself becomes the metronome of the whole video. The original slack film uses only this move as its skeleton.

## Motion essentials
- Each chapter is one full-screen layer: `translateY` pushes from +1080 to 0 while the old chapter is pushed in sync to -1080. The two layers' displacement must be strictly synchronized with the same easing; any speed difference reads as "sliding through each other".
- Push easing is a heavy ease-out `cubic-bezier(0.12, 0.9, 0.2, 1)` (fast in, slow stop), done in 26f (at 95% by ~12f). For chapter i, y = (1 - own push progress) x H - next chapter's push progress x H. One formula handles both entry and exit. The whole stack gets vertical directional blur based on speed.
- The new chapter's top edge carries a 56px gradient seam shadow (the new chapter's hue-tinted dark color, 0.42 to transparent, laid over the old chapter) plus a 2px lit edge on the new chapter's top edge, both returning to zero after landing. The physical "push out" contact feel depends entirely on this.
- The demo is in a "Swiss poster" style (product video-shotcraft, one selling point per chapter): chapter 0 opens near-black, then three chapters in cobalt #2d4cff / vermilion orange #ff4d1f / acid lime #cdf23a (dark text), hues spread about 120 degrees apart. Each chapter has a left column with eyebrow title + 116px extra-bold two-line headline + 40px description, and a right column with a large-type UI card designed for the shot (chatting with the agent / beat timeline / delivery pipeline). The color plate is lit at top left and darkened at bottom right, in the same light direction as the card shadow.
- All in-chapter animation is staggered after the push: the headline rises from below its line only 12f after the push starts (at 95%), and small UI actions (typing then message pops in / waveform handing over to the current shot / delivery steps ticked one by one) go in the hold.
- Push interval ~44f (demo pushes start at 22/66/110f). Unmount layers once they leave frame. In the last 28f, a very slow 1.5% push-in.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Push duration | 26f, heavy ease-out | <20f reads as a flash cut; linear constant speed reads as a roller shutter with no "clunk" |
| Hold between chapters | ~18f still plus the push tail, total in-chapter dwell ~44f | The chapter is the content stage; <25f and the viewer gets pushed out before reading |
| Seam shadow | 56px on top edge, chapter's dark tone 0.42 gradient + 2px lit edge | Without it the two screens look like sliding double exposures; >80px reads as the new chapter having a black border |
| Background color | One saturated color per chapter, adjacent chapters far apart in hue | Adjacent chapters in the same color family read the "chapter change" as a "tweak"; a grayscale chapter can only be chapter 0 |
| Content pinned | Window cards / decorative bars use absolute in-chapter coordinates | If content is positioned relative to the viewport it "floats" over the push animation and gives the trick away |
| Number of pushes | 2-4 chapters | 1 push makes no rhythm; >4 and viewers start counting background colors and tire |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- Division of labor with wipe-transitions: there, neither page moves and one geometric boundary sweeps across for the handoff (neutral, usable anywhere). Here, both pages move and one rigidly pushes the other out (physical, with built-in chapter rhythm). Use that card for a single seam and this card for the skeleton of the whole video.
- Choose at the same level as the three styles of shot-transitions: this card is mid energy with a fixed upward direction. Seams that need a large energy drop (such as going into the outro) should give way to the white-flow push.
- A uniform direction is where the skeleton feel comes from: every chapter in the video pushes from the bottom edge. Switching midway to left pushes or top pushes breaks the metronome. If you want to change direction, do not use it as a skeleton.
- During a push both chapters are on screen and both are full-screen layers. Keep in-chapter animation (card entrances etc.) out of the 26f push window (wait at least until 95% landed), otherwise both chapters move and the eye has no anchor.
- In production use the saturated tier of the brand palette for background colors. When saturation is too low, the "window card pinned on a colored base" relationship cannot be read and degrades into "each card changes its own background".

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/bottom-push-stack-wipe/
(BottomPushStackWipe.tsx)
Original source: slack-promo 22-27s
