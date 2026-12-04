---
id: ui-entrance/row-embed
name: "Row Embed"
summary: "Content rows drop from the air like cards, flatten out of a rotateX tilt, and at the moment they embed an accent-color seam lights along the bottom edge."
use: "Detail page or list shots about \"structured data growing into the page\"; batch entrances of row-level content."
duration: "about 2s (12-68f)"
energy: 3
tags: [rows, list, embed, drop-in, detail-page]
---

## Intent
The rows of a detail page are not "shown," they "grow in." Each row drops from the air and fits tightly into the page layout, and the accent-color seam at the moment of embedding is the visual sound effect of it clicking into place.

## Motion essentials
- Rows fly in one by one from above on a beat that speeds up as it goes (the final stretch slams into the slot with speed + vertical motion blur). rotateX flattens from an upward tilt, and scale overshoots slightly before a press rebound.
- Each row position is first covered by a patch of the page's real background color + a very faint dashed slot frame as a placeholder. After landing, the patch disappears and lets the texture show through; the slot's contact shadow tightens and solidifies as the row approaches.
- At the moment of embedding, a 2px accent-color seam on the row's bottom edge spreads from the center to both sides and then fades.
- At the same time the camera slowly tilts down and pushes in slightly, so the row rain and the camera move run in parallel; the page fills the frame throughout.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Beat | cue = 12/22/31/39/46 (spacing shrinking 10 to 7), flight 12f, the last row lands at 58f and the accent seam finishes at 66f ≤ the shot's 68f budget | First work out "when the last row lands," then set the cue spacing; beat × rows must fit the budget (the same core arithmetic as the document-typewriter-reveal card) |
| Flight pose | `perspective(900px) translateY(−120·air) rotateX(16°·air)`, progress easing bezier(.5,0,.8,.75) (still has speed at the end), scale 1.06 to 0.995 then a 4f press-bounce back to 1 | Flattening rotateX is what makes it read as "embedding"; a pure vertical drop reads as a sticker |
| Flying body | backgroundImage takes the full-page screenshot, backgroundPosition with a negative offset crops out that row | Cropping texture does not redraw content (Q1); redrawn rows show visible differences from the page's font rendering |
| Empty-slot patch | The row position is first covered with a patch of the page's real background #f9f6f1 (sampled per pixel; whiter reads as a single whiteboard) + a 20% dashed slot frame, disappearing 2f after landing | Without the patch, the row baked into the texture shows through first and the fly-in becomes a "ghost double" |
| Embed flash | A 2px accent-color seam on the bottom edge (feathered at both ends) spreads from the center to both sides over 5f (Easing.out cubic), fades over 8f, with a 7px glow | The seam is only on the bottom edge and flashes only once; flashing on all four sides reads as a selection box |
| Camera | cy 500 to 740, zoom 1.12 to 1.25, 68f eased tilt down + slight push | Running the camera move alongside the row rain creates a "growing as you watch" feel; if the camera waits for the rows to finish, the shot drags. At both the start and end the page must fill the frame; showing beyond the page top/bottom is empty dead space |

## Sound
Pin transition-soft to the section cut-in (pinned at f475 in the template film). Do not give each row landing its own sound: with many rows at even spacing, per-row pops turn into a machine gun. The accent seam on screen is enough as a "visual sound effect" (S2 negative self-check).

## Known pitfalls
- The fly-in endpoint must be a real slot in the page layout, embedding as soon as it lands (Q9). The requirement is "fly in from the air and embed into the dashboard"; hovering above without landing looks fake.
- Light effects such as the accent seam must be clipped inside the rounded-corner boundary of the element carrying them (Q4 ruling). Light spilling past rounded corners is a typical source of a cheap look.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/row-embed/RowEmbed.tsx (originally template/src/aifl/live/SceneDetail.tsx)
