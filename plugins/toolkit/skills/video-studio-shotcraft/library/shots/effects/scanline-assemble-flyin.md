---
id: effects/scanline-assemble-flyin
name: Scanline assemble fly-in
summary: The page opens as a blueprint artboard with only a grid and dashed slots; a bright scan line sweeps down, and as it reaches each slot that component flies in from off frame and snaps into place with overshoot, directional motion blur, and landing corner marks, so the page is fully assembled exactly when the scan ends.
use: Openings where "the page builds itself"; core demos for AI site builders or auto-layout products; capability stories that go from blank to finished.
duration: "about 5.2s (156f@30fps)"
energy: 4
tags: [effects, scan-line, fly-in, page-assembly, blueprint]
---

> Energy: Medium-high (the scan line is steady, but every component fly-in is a hit, with density building up)

## Intent
Give "the page is being generated" a believable construction order: the scan line is the construction progress bar,
and components flying in from off frame and snapping into place are the construction actions. The key is that **the last block lands exactly when the scan finishes**.
If the scan line finishes early or components trail behind, the causality of "scan drives assembly" falls apart.

## Motion essentials
- Frame 1 is already the full "construction drawing": a full-screen blueprint grid (24px fine lines α.045 + 120px major lines α.085), a 1640×860 dashed artboard outline
  with width dimensioning, and a dashed slot for each component (with small labels like `H1 820×250`), so the viewer first sees "what will be installed and where"
- Scan line runs 8 to 92f at **strictly constant speed** across artboard y −20 to 880: white core + three layers of electric-blue glow, both ends extending 60px past the artboard and fading;
  the 180px of grid behind the line is lit, and **the page background color is "painted" in** (the artboard surface mask moves down with the scan line)
- Landing frames are derived back from the slot's bottom edge: `land = frameAtY(y + h)`, sorted by bottom edge and clamped to a minimum gap of 4f; the 14f flight **takes off early**,
  so the component and the scan line arrive together. Demo measured NAV 19f, BADGE 29f, H1 55f, BODY 66f, MEDIA 75f, CTA 79f, STATS 88f
- Each of the 7 components has its own off-frame start: nav from above (0,−260), badge / H1 / body from the left (−620…−980), media card from the right (+900,+80, 6°),
  CTA / stats row from below (+420…+460); `EASE.overshoot` snaps in with ~8% overshoot, and rotation of ±2-7° returns to zero in sync
- During motion, velocity is computed from the difference in pose centers, and `SpeedBlur` drags a trail along the flight direction (0.32×velocity, ≤18px), cleared 4f after landing
- Landing: the slot's dashed line disappears within 4f; four electric-blue L corners (arm length 22px) bite in from a 20px outset to 10px, `land+1→+4` lit, `+5→+14` retract;
  the full-width nav does not get them
- Status line `BLOCKS 0n / 07` + a live stopwatch; after the last block lands it switches to `✓ BUILT` and the stopwatch freezes, the blueprint grid drops to 30%,
  the media card (a galaxy sample-film shot) brightens one step, followed by a ~50f hold

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Scan line | 84f constant speed, artboard y −20 to 880 | The finish time should be slightly later than the last block's landing, so it reads as "scan done means build done" |
| Trigger conversion | land = SCAN0 + (y+h−Y0)/(Y1−Y0)·(SCAN1−SCAN0) | To change the scan window, change only the four constants; flight duration FLIGHT is the early-takeoff amount, and removing it becomes "moves only after being scanned" |
| Minimum gap | prev + 4f | MEDIA / CTA with close bottom edges would land together; only after clamping do you get the "one block at a time" density |
| Fly-in distance | 260-980px off frame, set by where the component sits | Under 200px it reads as "jitter into place", not coming from off frame |
| Fly-in rotation | ±2-7° | Over 12° it reads as "tumbling" and does not sit flush when it snaps in |
| Fly-in easing | EASE.overshoot, 14f | The overshoot is the feel of "magnetic snap"; pure ease-out becomes a slide-in |
| Motion blur | directional SpeedBlur 0.32×velocity, ≤18px, cleared on landing | Isotropic blur reads as out of focus rather than speed; not clearing it leaves a permanent blur layer |
| Landing corner marks | outset 20 to 10px, arm length 22px, 3f lit / 9f retract | The corner marks are the visual stand-in for the "click" of locking in; a full outline flash reads as a debug box, and firing it 7 times violates Q4 |

## Known pitfalls
- **Trigger timing is bound to the slot boxes in PLAN**: after changing the page template, every component's box must be re-measured, or components will fly in before the scan line arrives
- Components are absolutely positioned inside `Fly` with the slot as origin; the corner mark layer is an SVG inside the component (overflow:visible),
  so if the component itself has `overflow:hidden` it clips the outset corner marks. Put the media card's clipping on an inner layer
- The page background "paint-in" uses a linear-gradient mask on the artboard surface (following scan line y), and the blueprint grid is a separate layer;
  both follow the scan line, but do not mask the grid too, or the area below the scan line becomes dead black
- Shares the "the scan line is the cause" logic with `scanline-annotate-focus`; the two cards can be chained (assemble first, analyze after),
  but the scan line should change direction or leave a gap, or it reads as a repeat
- The page content is the video-shotcraft landing page (lens-engraved mark + wordmark nav, "Shoot the / launch film." H1, sample-film shot card); accent colors (electric blue / cyan) come from LOOKS.midnight, and reskinning means changing L

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/scanline-assemble-flyin/
(ScanlineAssembleFlyin.tsx)
