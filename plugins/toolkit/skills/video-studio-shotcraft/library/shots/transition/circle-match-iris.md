---
id: transition/circle-match-iris
name: Circle match iris
summary: A circle-matched iris cut. The iris bursts open from the center of a circular element on the page, and a circular chart on the new page inside the iris connects onto the same circle; the match cut gives the iris a semantic anchor.
use: Seams where the foreground has a circular element (avatar / icon / round button) and the next scene has a circular subject (donut chart / ring progress); transition technique card.
duration: "5.5s / 165f (entry and focus 40f + windup 7f + circle handoff and iris open 37f + sweep 58f + still 47f)"
energy: 4
tags: [transition, iris, match-cut, circle, data]
---

## Intent
A plain iris (the original vocabulary entry) opens from any point, and viewers only read "the page changed". This card welds it to a match cut: the iris must burst open from the center of a **real circular element** in the foreground, and the new page growing inside the iris has a circular chart that lands exactly on the same circle. What viewers see is "the avatar's circle became the chart's circle", and the circle itself carries the story (this person to this person's data). This is how a match cut lands in a UI context: driven by circle-to-circle semantics, not compositional coincidence. Like the three travel styles, the next scene is present inside the foreground in advance, but the anchor is an abstract shape instead of a container.

## Motion essentials
- **Strictly concentric circles in both scenes is the vital point**: hardcode the anchor center as one set of constants (demo: CX=540, CY=540, = leaderboard row left edge + padding + rank column + avatar radius). Avatar, ripples, clip-path circle, new-scene ring and dial all reference the same constants; computing coordinates separately will always miss center.
- Focus guidance: dim the other rows to ~32% brightness and brighten the anchor's row. The avatar does two scale-up pulses + two spreading light rings (18f / 30f). The camera slowly pushes in 3% with the anchor as transform-origin (the anchor stays still on screen). At 40-47f the avatar shrinks to 0.9 as anticipation.
- **Circle handoff = a solid disc hollowing out into a ring**: at the moment the iris opens, the new scene ring's stroke width equals its diameter (it looks exactly like the solid avatar). Within 28f the radius grows 36 to 300 and the stroke shrinks to 44px (expo-out), the color going from solid fluorescent to a dark track. Iris radius = ring outer edge + an ease-in accelerating expansion (adding 2400px over 54-84f), so "the ring pushes the iris open", and the circle handoff always happens before the iris fills the screen.
- The old page simultaneously scales from 1.03 to 1.22 around the anchor and darkens (ease-in). The iris outer edge carries a drop shadow plus a fluorescent lit ring that appears only in the early opening, so the new scene "presses" on top of the old page.
- Ring sweep: strokeDasharray = sweep x circumference, rotate(-90) to start at the top. 60-118f slow start with a long tail to 87%. The 200px center number counts in sync with the sweep, and a soft glow on the arc head follows the pen tip.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Anchor pulse | 2x scale 1 to 1.16 + two light rings spreading (starting 18f / 30f, 22f each) | Without focus guidance, viewers cannot find the center when the iris opens |
| Circle handoff | Solid disc to ring: r 36 to 300, stroke 72 to 44px / 28f expo-out | If ring and iris grow independently, "the avatar becomes the chart" cannot be read |
| Iris expansion | Ring outer edge + 0 to 2400px / 30f bezier(.62,0,.32,1) | Faster than 20f and the handoff is not seen; a center offset >10px gives it away at a glance |
| Old page pushed back | scale 1.03 to 1.22 + brightness 1 to 0.45 / 34f ease-in | If the old page stays still, the new scene looks like a round sticker pasted on top |
| Sweep | 60-118f to 87%, bezier(.4,0,.12,1), number counts in sync | Number out of sync with the sweep reads as two animations; too fast (<40f) and the number cannot be read as climbing |
| Ending | Still 47f after sweep completes (only dial slow turn 0.06 deg/f + arc glow breathing) | R1 |

## Known pitfalls
- The demo is a handmade video-shotcraft weekly output leaderboard (dark scene, fluorescent green; scene A creator ranking, scene B this week's output target ring). The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- On real assets, measure anchor coordinates from the screenshot (devtools / rulers). What you measure is the element box, not the visual circle center; for avatars with padding take the content's center. After measuring, render one frame, and if it does not align adjust the constants. Do not trust the first measurement (same ruling as the counter-center case in transition-travel A, letter counter travel).
- The foreground anchor must be a **true circle**: using a rounded square (border-radius < 50%) as the anchor makes the square-to-circle mismatch obviously fake when the iris opens. When the anchor in a real screenshot is a rounded square, cover it with a same-color patch first and then lay a true circle on top.
- The semantics must pair: avatar to personal data, product icon to product metrics. Circle to circle is only the shape; "this circle's content becomes its expansion" is why the match cut works.
- One style per seam, same rule as shot-transitions. This card has its own chart growth section, so do not stack extra entry animation on the new scene inside the iris.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/circle-match-iris/
(CircleMatchIris.tsx)
