---
id: opening/orbit-ring-title-open
name: Orbit ring title open
summary: Eight dark 16:9 content cards orbit at constant speed on a 720x380 ellipse over a graphite dark field while a centered two-level title de-blurs into place, a fluorescent marker block sweeps across the keyword, and an optional ending blurs the title out while the ring keeps turning to hand off.
use: First shot of an opener meaning "this product has a whole set of things"; the front-door shot for asset libraries, template libraries, feature matrices or case collections; when real moving product footage should carry a claim instead of laying screenshots out as a static grid.
duration: "150f (5s@30fps; after the marker block settles at f64, 2.9s of steady orbit + very slow push-in; with HANDOFF_EXIT on, the exit and handoff start at f118)"
energy: 3
tags: [ui-entrance]
---

Full one-line description from the source: eight dark 16:9 content cards are evenly spaced at 45° on a 720x380 ellipse and orbit at constant speed on a graphite dark field. The card bodies never tilt; depth comes only from sin θ, giving ±12% scale, z-order, and dimming plus defocus in the distance. While the ring opens, the card contents are frozen on their first frame, and after f24 all eight start playing together. The centered two-level title de-blurs and sinks into place letter by letter. The moment the keyword lands, a fluorescent marker block sweeps in from the left and fills it, and the letters it passes over invert to ink. A mono subline floats in after. Optionally, at the end the whole line defocuses and fades out while the ring keeps turning to hand off to the next shot.

## Intent
An opener that wants to say "we have a whole set of things" most often lays screenshots out in a grid. A grid is static, though, and the viewer reads "a pile of images", not "a set of products that move". This card turns the display into a **circular tour**: eight cards orbit an ellipse at constant speed, there is always a card entering and a card leaving the frame, so the picture carries a built-in hint of "there is more", while the title stays pinned in the center and is not affected.

The key tradeoff is that **the card contents really play**. With static screenshots on the ring, the viewer only recognizes "a carousel". With real motion running inside the cards, the same ring instantly becomes "the product at work". But if all eight cards start playing at once, eight animations fight for attention and none of them can be read. So during the entry the card contents are **frozen on the first frame**, and they all start playing together after the ring opens and the title begins. The viewer's attention order becomes: first recognize a ring of product footage, then read the title, then notice that everything inside the cards is moving.

## Motion essentials
- **Position on the ring**: `θ = -π/2 + i·2π/8 + t·0.3`, `x = 960 + cos θ·RX·ringScale`, `y = 540 + sin θ·RY·ringScale`. An ellipse with RY/RX ≈ 0.53 reads as "a ring seen from above"; a perfect circle reads as a turntable. The elliptical orbit itself is drawn as a hairline in the accent color at 16% opacity, traced with pathLength during entry at 0-30f.
- **Card bodies never tilt**: a card only changes position with θ. Its own transform is scale only, with no rotation at all. Depth is entirely given by `depth = sin θ` (+1 = bottom of frame, near; -1 = top, far): `scale = 1 + 0.12·depth`, `zIndex = 10 + round(depth·5)`. In the distance (depth<0) add `blur(1.6·|depth|px)` + a darkening layer (depth of field + aerial perspective); near cards get a little top light. Scale, z-order and brightness must all be driven by the same depth, or "a far card covers a near card" happens.
- **Ring entry**: f0-24 `ringScale 0.62 to 1` (expo-out, 80% done in the first third of the time), opening from the center. At the same time each card fades in: card i fades in over 11f starting at frame `2+1.5i` and grows 0.9 to 1. The opening and the fades overlap, so it reads as "the ring grows out" rather than "cards being stuck on one by one".
- **Freeze on the first frame, then play**: card content is wrapped in `<Freeze frame={max(0, frame - 24)}>`. Before f24 all eight cards stay on their own frame 0; from f24 they all enter their normal timeline together.
- **Decoupled card coordinates**: card content is drawn at 960x540, and the outer layer scales it to card width with `scale((CW·s)/960)` + `transform-origin: top left`. The content component does not need to know it is scaled down, so swapping in real screenshots or other shot card components from the library needs no code change. Stroke-style cards use `pathLength={1}` for the dash, so path length does not affect the first frame.
- **Two-level title, letter-by-letter blur-slide**: the top line is 64px secondary gray (starts f10, stagger 1f, 27f per letter); the bottom line is 156px hero type (starts f18, stagger 2f, 32f per letter, heavier and slower). Each letter has two channels that start together but end differently: de-blur runs the full per-letter duration (`blur (1-p)·fontSize/6`), and the sink takes only the first third (`translateY (1-p)·fontSize·0.22`), easing quint-out. Position stops first and blur stops later, which gives the letters the feel of "landing, then continuing to come into focus".
- **Marker block sweep + invert**: `spring(frame-50, damping 20, stiffness 190)` drives `scaleX` (capped at 1.03), `transform-origin: left center`. The block is 0.14em wider than the text on each side and sits under the letters. The text is drawn in two layers: the white text layer is clipped away on the left of the block's leading edge, and the ink text layer (onAccent) is clipped away on the right of the leading edge. The leading-edge position is converted into the text box as `(m·(W+0.28em) - 0.14em)/W`. Swept letters invert, which reads as "run over by a highlighter".
- **Title scrim**: a dark radial scrim sits above the card layer and below the text layer, so near cards passing behind the title are darkened.
- **Hold**: f40-150 the whole frame pushes in smoothly by 2.5% while the ring keeps orbiting at constant speed.
- **Exit (optional, HANDOFF_EXIT)**: from f118, over 10f the whole line goes `opacity 1 to 0` + `blur 0 to 6.5px`, and after that only the ring keeps turning. Turn it on in a finished film when cutting to crash-zoom or a straight cut through a shallow scene; a single-shot demo stops on the full poster.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Ellipse radius | RX=720 / RY=380 (cards 400x225) | RY/RX≈0.53 is the sweet spot for "a ring seen from above"; as the ratio goes to 1 it reads as a round turntable, toward 0.3 cards crowd into a strip at the top and bottom edges |
| Card count | 8 (45° apart in azimuth) | 8 cards at this radius never overlap at any angle; with >=10 cards, enlarge RX/RY to match or near cards hit the edge |
| Orbit speed | 0.3 rad/s (about 86° in 5s) | **Do not speed it up because it "looks slow"**: above 0.5 rad/s cards sweeping past the frame edge flicker, and it upstages the title |
| Ring entry | f0-24, scale .62 to 1, expo-out | <15f looks like a popup; >30f and the ring is still growing when the title starts, so the two cover each other |
| Per-card fade-in | Card i from frame `2+1.5i`, 11f | A 1.5f step is just enough to read "one after another"; >3f and the last card arrives after the title |
| Play start frame | PLAY_START=24f | Must be >= the frame where the ring finishes opening; starting earlier makes eight animations fight during the entry |
| Depth | Scale ±12%, distant defocus <=1.6px + darkening | Scale >15% shrinks the top card to an icon and the ring reads as a "perspective tunnel"; defocus >3px makes far cards read as dirty |
| Title | Top line 64px/500 gray + bottom line 156px/600 white | The ring keeps moving, so the hero line must be big and heavy enough to hold the frame; equal sizes on both lines lose the hierarchy |
| Per-letter rhythm | Top line stagger 1f / 27f per letter; bottom line stagger 2f / 32f per letter | A 1-2f stagger gives the feel of "the whole thing de-blurring"; >=3f reads as a letter-by-letter typewriter |
| Marker block | From f50, spring damping 20, fluorescent yellow-green #c6f432 | damping <14 bounces the block edge; on a dark field it is the only highly saturated block, do not add a second one |
| Subline | video-shotcraft logo + lowercase wordmark 30px + mono 26px "SHOT RECIPE CARDS" (letterspacing 0.2em), floats in over 16f from f60 | Widely spaced mono reads as a "product code name"; in the title's font it reads as a second title line; do not write numbers that go stale, such as a card count |
| Exit (optional) | f118-128, blur 0 to 6.5px | The whole line defocuses together; **a per-letter exit reads as a second entrance** |

## Known pitfalls
- **Cards must not tilt with θ.** As soon as you add `rotate(θ)` to the cards, the ring turns from "a display" into "a roller coaster", and the text inside the cards goes crooked, so readability drops to zero. Cards change position only, never angle.
- Card content must carry a static skeleton on its first frame (background, border, labels, dim track). The freeze shows frame 0, so if a card's animation "draws itself from nothing", those 24f of entry are eight blank cards. Every placeholder card in the demo adds a dim sparkline / faint draft lines / a persistent prompt glyph exactly so the first frame is not empty.
- `zIndex` must follow depth. With scale but no z-ordering, DOM order makes later cards cover earlier ones, and the near-large/far-small depth falls apart on the spot.
- The marker block and the text layering go together: block `zIndex:0` + text `position:relative; zIndex:1`. If you miss the relative on the text, the block covers the text (in a stacking context, static elements are placed after positioned ones).
- The title's `white-space: nowrap` is a precondition for the marker block. The block's 0.14em outset on each side and the invert clipping both assume the highlighted phrase is in one line box. If it wraps, the block breaks into two pieces across lines. If you change the letter count of the highlighted word, update W in the leading-edge conversion to match.
- The ring is a background layer but it never stops moving, so **do not stack a second moving thing on the ring** (particles, light sweeps, breathing gradients). With one continuous motion already on screen, a second one makes the frame lose its hierarchy.
- Split with `carousel-3d`: that card is true 3D (`rotateY + translateZ` + backface-hidden); cards turn to the back of the ring, which suits seamless-loop pure display. This card is a 2D ellipse with fake depth; cards always face the viewer, which suits an opener of "ring as base + foreground title". Use the former if cards should flip around, and this one if the title must hold the frame.
- The demo's eight cards are original generic DOM placeholders (dark product cards + one fluorescent accent color, card frame shadow and brightness change with depth), with no product screenshots. In real use, swap them wholesale for your own shot card components or real page screenshots; none of the ring logic needs to change.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/orbit-ring-title-open/
(OrbitRingTitleOpen.tsx)
