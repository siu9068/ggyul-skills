---
id: interaction/collab-cursor-moves
name: Collab cursor moves
summary: Collaboration cursors as actors. cast-ensemble, a five-cursor ensemble ambience layer (staggered fly-in, sine drift, typing cameo, gathering around to watch).
use: Canvas scenes on collaboration or multiplayer themes, to give the frame the warmth of "the team is here".
duration: "A ~5.2s (156f)"
energy: 2
tags: [interaction, collaboration, cursors, ambience, canvas]
---

> Energy: A low-medium (ambience layer, can pad any duration)

## Intent
In the library, the cursor has always been an "operating tool" (the cursor in cursor-flyover is
a single cursor giving a click tour). This card promotes collaboration cursors with identity name tags into
**actors**: five cursors enter staggered and then keep drifting as ambient particles, and the whole sense of
"the team is here" depends on them; one of them can also stop and type (a cameo role). SVG cursor + name tag chip
costs very little and carries a lot of narrative density; it is the cheapest visual argument for a
"collaboration" theme.

## Forms
| Form | How | Use |
|----|------|------|
| A cast-ensemble | 5 named colored cursors spring in staggered onto the video-shotcraft storyboard whiteboard (avatar group pops out on the same frame, sticky notes carry author colors), then double-frequency sine drift to stay on scene, then one hangs on an insertion point and types the brief card title, then at the end everyone smooth-gathers around to watch | Full-film ambience layer for canvas/whiteboard products; background liveness of "others are here too" beyond the main content |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A entrance | 5 cursors with delay 2/7/11/16/22f staggered, spring(damping 15, stiffness 80); name tags fade in 10f later + rise 12px; the top-right avatar group pops out on the same frame (slot width grows as they pop) | Name tag appearing on the same frame as the cursor reads as a sticker; fading in as it decelerates is "the person arrived and introduced themselves" |
| A drift | two-frequency sine sum (0.055/0.021 rad/f, different phase per cursor), amplitude ±40/26px | Single-frequency sine reads as a pendulum; two frequencies out of phase is "the randomness of a human hand" |
| A typing cameo | 48-104f types 29 characters (1.6-2.4f per character deterministic jitter, extra 0.9f pause after spaces); the cursor arrow hangs on an inline insertion-point anchor and follows line wraps; the hand is steady while typing (drift pressed to 0) | Computing arrow and insertion point positions separately is bound to misalign; an inline zero-width anchor lets browser layout do the math for you |
| A gather | from 98f, 28f smooth to watching positions around the card (not covering the title or eyebrow); drift amplitude decays to 25% and stays | Drift must not go to zero after gathering: a completely still cursor group reads as frozen |

## Known pitfalls
- The demo was tuned on a hand-built frame (porcelain-white whiteboard + sticky notes + brief card, the board name
  carries the video-shotcraft logo, title "Ship a launch film by Friday."). The parameters are a tuning starting
  point, not production final values; validate against real assets on first production use.
- Name tag color = identity code and must stay consistent across the film (if blue = Designer, it stays blue).
  Changing color mid-way makes viewers think it is a different person.
- When changing the title copy, keep the character count and space count, so the typing rhythm (per-character
  jitter is taken by index, extra pause on spaces) and the ending frame stay the same.
- Drifting cursors must never cover the main content being read: the ambience layer yields the stage, and the
  drift range avoids the subject's safe area.
- Division of labor with cursor-flyover: that one is a cursor "operating the UI" (clicks carry a payload); in this
  card the cursors "perform for you" (the movement is the plot). When a cursor needs to click something, go back to
  that card.
- Sound: one very light pop per cursor on entrance, silence during drift, light keyboard sound during typing.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/collab-cursor-moves/
(CursorCastEnsemble.tsx)
Original footage source: figma-devmode 0:05 + miro-promo full film + pitch-app 82-90s typing cameo
