---
id: opening/stroke-segment-build
name: Stroke segment build
summary: Broken strokes become a word. The title is split into a dozen or so disconnected stroke segments that light up one by one in shuffled order; it is unreadable for the first 70%, and the meaning snaps into place the moment the last segments land.
use: 'Suspenseful opening reveal of a product name or big number; at most once per film. Split with type-assembly / draw-svg-trace: those are "watching letters get assembled or drawn"; this card is "delayed reveal of meaning".'
duration: "165f (5.5s; hold 2s after the reveal at f105)"
energy: 2
tags: [typography]
---

## Intent
The Alien title sequence ruling: the title is not drawn, it "develops". It is split into discrete stroke segments lit in shuffled order. For the first 70% of the time the viewer only sees mysterious fragments, and the moment the last few segments land, they suddenly read what the word is. "The moment of recognition" is the hook, and the hook's strength depends on how long the unreadable stretch lasts and how late the key segments are held back.

## Action phases
| Phase | Frame reference | Content |
|------|------|------|
| 1 Dark field | f0-12 | Deep purple wall + very faint wall light, still (not dead black) |
| 2 Shuffled lighting | f12-72 | Start times of the first 13 segments follow an ease-out distribution (gaps from 9f getting denser down to 3f). Each segment does a 7f neon ignition flicker (on, off, on, half, on), then holds at 0.58 brightness |
| 3 Held breath | f72-86 | 14f with no new segments, only the faint hum of current in the tubes. The tightest beat of suspense |
| 4 Key segments | f86 / f93 / f99 | Lower spine of S, then middle bar of H, then bottom of the P bowl, in three beats |
| 5 Reveal | f105 | All tubes go 0.58 to 1, current surges to 1.25 and falls back (the sign's own wide glow surges once), the whole word scales 1 to 1.02, wall and floor light up |
| 6 Freeze | f113-165 | Subtitle rises, then hold; the camera pushes in very slowly 1 to 1.035 the whole time |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Segment granularity | 4 letters, 16 segments (monoline geometric letters 260x400 each, tube width 30, round caps, 4% electrode gap left at each end) | Too few segments and the suspense is short; too fragmented reads as noise. S is split into two opposing arcs of 3 segments each |
| Shuffle table | Hand-ordered: jumps across letters at random, and the "readability key segments" (lower spine of S / middle bar of H / bottom of P bowl) are held to the last 3 | Lighting in order = no suspense; key segments early = the answer leaks too soon |
| Lighting rhythm | Sparse to dense (9f to 3f, `stagger(.., EASE.out)`), then a 14f held breath, then three beats at 7f/6f | Even spacing has no tension; a held breath <8f is not felt, >20f reads as stuck |
| Unreadable stretch | The first 13 segments (about 60% of the duration) do not reveal the word | QA: pull a middle frame and ask "could I guess it?"; if yes, reorder |
| Half to full brightness | 0.58 during suspense, 1.0 on reveal + surge to 1.25 | Too bright during suspense (>0.8) and the reveal has no "power on" contrast |
| Landing pulse | scale 1.02 + light surge | A neon sign is an object hung on a wall, and large scaling looks fake; leave the impact to the light |
| Wall light | Ambient = 0.12 + 0.5 x fraction of segments lit + reveal/surge | The more tubes, the brighter the wall, which is physically believable; a constant wall light takes the weight out of the lighting |
| Floor reflection | Mirrored along the floor line, blur 5px, opacity 0.42, fading with distance from the floor | Write the mask in local coordinates before the mirror; everything above the floor line must be fully transparent |
| Unlit segments | Not rendered (conditional), not opacity 0 | Precondition for a truly still ending and for "not leaking the answer" |

## Known pitfalls
- The demo is a neon sign version (aurora dark field). For other materials (LED segment displays, glowing outlines) retune the ignition curve and the half-brightness value.
- Supporting text on a dark background should be light gray. In the demo's first version the top title was dark gray on a deep background and invisible (caught by the P1 self-check).
- Do not draw a separate radial light blob for the reveal glow; it forms a dirty bright spot in the middle of the word. Let the sign's own wide glow (shaped like the letters) surge once.
- The reflection renders the whole sign twice (each pass has two SVG Gaussian blur layers), doubling a single shot's render cost. When performance is tight, cut the reflection first.
- Word length cap: 4-6 letter words work best. Long words make the unreadable stretch hard to control and the segment count explodes.
- This card relies on the "moment of recognition", so the title must be a word the viewer knows (a product name, SHIP, LIVE and similar). A made-up word has nothing to "recognize".
- Sound: each segment lighting gets a short neon-ignition electric tick (sparse, volume stepping down). The held breath keeps only the low hum. The landing frame gets one impact + optionally a riser bed.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/stroke-segment-build/
(StrokeSegmentBuild.tsx)
