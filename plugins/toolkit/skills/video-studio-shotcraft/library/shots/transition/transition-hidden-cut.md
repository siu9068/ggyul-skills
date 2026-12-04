---
id: transition/transition-hidden-cut
name: Transition hidden cut
summary: Three hidden-cut transition styles (foreground occlusion invisible cut, versus slam open, warm light leak) that hide the hard cut inside 1-3 frames of occlusion, impact or light peak, so viewers never see the scissors.
use: Joins between two shots that need a "traceless scene change" or a "ceremonial opening" (technique card, chosen at the same level as the three shot-transitions styles).
duration: "n/a (technique card; frames per style are in the parameter table, taken from adjacent shot budgets)"
energy: 3
tags: [transition, technique, hidden-cut, occlusion, light-leak, versus]
---

## Intent
Same family as shot-transitions style A flash-cut: flash-cut covers the hard cut with a white flash layer, and these three styles swap in three other "blinds": a sweeping foreground card (A), the impact frame of a collision (B), and a light leak climbing to its peak (C). The shared principle is magician's misdirection: the hard cut happens in the 1-3 frames when the viewer's eye is pulled away by big motion or strong light, and by the time they recover, the scene has changed. They never "see the scissors". flash-cut is the plainest; choose A for direction, B for ceremony, C for warmth.

## Three style selection
| Style | How | Seam it fits |
|----|------|----------|
| A invisible-cut foreground occlusion | An out-of-focus foreground object sweeps across close to the lens (oversized beyond the frame, soft edges = defocus + motion blur). In the occlusion frame that covers the whole screen, the background hard cuts from A to B; the foreground sweeps out and viewers think it is still the same shot | Page to page where the scene change should be completely traceless; the workhorse for faking "one take" |
| B versus-slam | Left and right half screens (two contrasting posters) with diagonal cut edges accelerate in from off frame and slam together. The impact frame has white flash + screen shake + VS stamp; the cut point is the impact itself | Openings or chapter heads with comparison/face-off semantics (old vs new plan, two products, before/after) |
| C light-leak-burn warm light leak | A warm light leak in three color temperatures sweeps along the diagonal. At the peak frame, when it swallows more than 70% of the old frame, hard cut to the new frame; as the light recedes the new frame is already in place | Chapter transitions wanting a warm or film feel; softer than a white flash, with direction and warmth |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A occluder | Dark brown out-of-focus foreground drawn with pure gradients: solid core 2600px + 340px soft edges on both sides (total width 3280), with a terracotta rim light on the leading edge; right to left over 14f (32-46f), bezier(0.3,0,0.7,1); cut point = the frame where the solid core covers 0..1920 (f39 in the demo, with one frame on each side covered by the soft edges) | The soft-edge gradient itself is the defocus + motion blur, no need for CameraMotionBlur (12x sampling is too expensive); light/dark overlays on the occluder must be masked to the solid area, otherwise they draw hard edges on the transparent soft edges |
| A near-object shading | A 640px soft shadow in front of the occluder (0 to 0.38 to 0.5) sweeps across the page with it | Sells the distance of "passing right by the lens" |
| A one take | Content drifts slowly sideways +40 to −40px (smooth) throughout, spanning the cut point; before the cut A gets dragged left 28px (ease-in), after the cut B settles back from 28px right over 14f (ease-out); page B's layout is shifted right 40px as a whole to offset the drift's end point | Sells the illusion of "the same shot nudged by the wind", half the credit for the traceless feel; the drift eats into the safe margin, so reserve room at the end point |
| A causality | At 24f, press Render (0.96 scale + darken + Rendering... spinner), then the sweep, then B "That's a wrap." render-complete ticket stub + stamp seating with a spring, checkmark drawing | Give an action before the occlusion and the result after the cut, and viewers read it as "done in a blink" |
| B diagonal seam geometry | clip-path polygon diagonal about 78 degrees (seam top x=1075 to seam bottom x=845); the two halves slam into place from ±1240px with ease-in(cubic) over 10f (18-28f), with horizontal motion blur by speed (capped at 36px) | Only ease-in acceleration gives a "smash"; a vertical seam reads as a PowerPoint split screen |
| B impact trio | Fired together on the impact frame (28f): paper-white flash 0.85 to 0 over 3f + whole-frame shake 16px·e^(−t/1.7) drying out over about 5f + VS round stamp pressed out by spring (damping 12 / stiffness 260, scale 1.9 to 1, one visible overshoot); plus an impact ring 16f + 12 radial speed lines 7f | All three must start on the same frame; one frame off and it falls apart; shake amplitude must clear the visibility threshold (perceptibility ruling) |
| B layout | Both sides as color-block posters: ink black "The old way" vs vermilion "With video-shotcraft", each with a 340px large number (14 days / 1 prompt) + 44px description + 32px list; after the impact numbers bounce 1.05 to 1 (2f later), descriptions staggered left first then right; from 54f a bottom conclusion bar (lens-engraved logo + brand slogan) sits over the diagonal seam | The numbers themselves are the comparison conclusion; put a question in the setup section, and an ink line foreshadows the diagonal seam (leave a gap at the text band, do not strike through the text) |
| C light layer | 3 radial gradient ellipses stretched along the diagonal (1.35:1, rotated −34 degrees) (#c2311a / #ff5a1f / #ffb347, long axes 3000/2300/1700px, screen, no blur filter) + a linear light band of gate spill on the top right edge, sweeping from top right to bottom left over 71f | Offset the light blobs as a trail along the sweep direction to avoid a perfectly concentric "flashlight feel"; gradients are soft by themselves, so skip the 90px heavy blur |
| C intensity envelope | ease-in (t²) climb over 28f (24-52, building up), cut hidden at the peak frame, ease-out settle over 43f (afterglow); at the peak add a 40% full-screen warm overlay + near-white hot core (opacity=intensity³) + a light 2f lift at the cut point | A slow climb with a fast settle reads as a glitch flash; the hot core only burns near the peak |
| C wash-out | Page filter at peak: brightness up 85%, contrast down 50%, saturate down 25%; the old frame's title fades to ~25% with light intensity | This is where the "burn-through" feel comes from; light that only layers without washing out reads as a sticker; if the title doesn't burn out along with it, the text visibly swaps at the cut |

## Known pitfalls
- The demos were tuned on procedurally drawn frames (A warm sand video-shotcraft render page / B paper comparison poster / C dark video-shotcraft viewfinder night to dusk, with the brand short line "Frame motion. / Craft the shot." cut in half by the light peak). The parameters are a tuning starting point, not final production values; on first real use, re-verify with real assets.
- Style C is the first light-effect technique added to the library after the Q4 light-effect ruling was lifted. Strictly follow the three Q4 constraints: single use (one place per video, not scattered), it only passes if it looks good on a normal-speed playback self-check, and the light serves the cut point rather than decorating. Using it in the same video as flash-cut counts as two light-effect hidden cuts.
- Style A's occluder must truly cover everything: in the demo a 2600px solid core only leaves about a 1-frame full-coverage window (mid-sweep speed ~530px/frame). After changing sweep duration or width, first calculate and inspect frame by frame whether the cut frame shows any background edge; one sliver of gap and the whole trick is exposed.
- Style B's VS block semantics only fit "comparison/face-off" content. Without a two-sided standoff, do not use it as a generic transition. Removing VS and keeping only the slam degrades it to a diagonal-seam wipe, and the semantic requirement drops accordingly.
- Transitions do not stack (same rule as shot-transitions): one style per seam. These three are chosen at the same level as the three shot-transitions styles; in one video, do not use both flash-cut and style C for the same kind of seam.
- Mark per seam at the storyboard stage (write it into the "key motion" column); frame budget comes from adjacent shots (R3).

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/transition-hidden-cut/
(InvisibleCut.tsx / LightLeakBurn.tsx / VersusSlam.tsx)
