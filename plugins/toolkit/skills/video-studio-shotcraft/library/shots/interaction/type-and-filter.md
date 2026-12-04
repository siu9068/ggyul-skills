---
id: interaction/type-and-filter
name: Type and filter
summary: Typing a search on a real UI, the grid converges by itself to one card, and a click passes through into the detail page.
use: The "operation narrative" segment of a feature demo; any interaction chain of search, filter, and entering a detail view.
duration: "about 2.5s (118-190f)"
energy: 3
tags: [interaction, search, filter, typing, click-through]
---

> Energy: Medium (an unhurried beat after the high-energy card-dealing segment)

## Intent
Let the viewer "follow along once": see clearly what was typed, how the page responds, and where the click lands.
This is the only shot in the film that simulates a real person operating the UI; the rhythm must feel like a human
hand, not a script.

## Motion essentials
- The camera hugs the search box (zoom 2.0, effective glyph height of typed text ≈30px) and types character by
  character, cursor steady then blinking; in the breathing pause after typing, it pulls out to the full wide shot
  (zoom 1.0) to watch the grid converge.
- After typing, leave a breath; then the non-target cards fade out and sink, staggered in reading order, and the grid
  converges.
- The target card slides to the first-row slot, floating up mid-way + its shadow widening.
- The pointer slides to the target card in the wide shot (constant on-screen size), a double-ring accent-colored
  (amber in the template film) ripple confirms the click, and the camera pushes through into the detail page to hand
  off the transition.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Typing speed | 3f per character (TYPE_START=128, "nano-lab" 8 characters ending ≈149) | Final value after the first version was reworked for being too fast ("unhurried"); interaction demos follow real human operating speed (R3) |
| Breathing pause | From end of typing to filtering FILTER_START=160, leave ~11f (0.37s) | Filtering immediately after typing reads as automated by a machine, and the viewer cannot follow the causality |
| Cursor | Steady while typing, then blinking on an 8f cycle; click at 176f, cursor disappears at 185f | Blinking during typing reads as stutter; the switch from steady to blinking is itself the signal "typing is done" |
| Filter exit | 25 non-target cards staggered in reading order at 0.4f intervals, each 5f fade out + sink 8px | Disappearing all at once reads as the page crashing; a stagger of even 0.4f is enough |
| Target card slide | 10f slide to the first-row slot, bezier(0.35,0,0.2,1), mid-way sin float z 18px, scale +0.02, shadow widens with the float | The end point must be a real layout slot (Q9); sliding to hover in the center of the frame looks fake |
| Click confirm | Two concentric accent-colored ripple rings (start offset 3f, 10f each, radius 14 to 54/78) + 3px outline + 40px glow, then the camera pushes in over 16f to zoom 2.2 | A single ring is too light to see; the push-in hands off to flash-cut, which covers the hard cut of the page change (component at upstream: repos/video-shotcraft/assets/lib/FlashCut.tsx; usage: from = cut point − 5, straddling the hard cut 5f on each side) |
| Search box | A patch in the page background color covers the placeholder in the texture (keeping the magnifier icon), and the text layer is typed on top | Laying text directly on the screenshot texture ghosts with the baked-in placeholder |

## Sound
Pin keyboard.mp3 to the typing segment and trim it via Sequence to 24f so it is exactly as long as the action (S4);
pin click-camera to the click (the loudest in the film at vol 0.6, S2 loudness layering); pin whoosh-fast to the grid
flying away.

## Known pitfalls
- The first version's typing + filter was reworked for being "too fast" (R3). The first version of an interaction
  shot is almost always too fast; start drafting at 3f per character.
- If after filtering the target card does not return to a real slot and instead hovers above the grid, it reads as
  fake (Q9; this once led to a near-total rewrite of the file).

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/type-and-filter/TypeAndFilter.tsx (originally the 118-190 segment of
upstream: repos/video-shotcraft/template/src/aifl/live/SceneFlyIn.tsx)
