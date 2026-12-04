---
id: ui-entrance/neon-frame-orbit-drop
name: "Neon Frame Orbit Drop"
summary: "After a neon frame draws itself first, the camera arcs around the page from left to right while every component and all text on the page drop down from the air on the same frame (matching soft shadows tightening in sync): a whole-page placement inside the frame."
use: "A one-time full-weight entrance of a single-page UI (as opposed to a tour or area-by-area reveal); the main visual reveal of a dark-scene neon section; sister shot of neon-frame-forerun."
duration: "frame draw ~0.5s + rotation with simultaneous drop-in ~2.5s + settle ~1s; whole segment ~4.7s (140f, rotation stops at 128f and leaves time to settle)"
energy: 4
tags: [neon, frame, 3d, drop-in, camera-orbit, effects]
---

> Energy: one large one-time move; once it settles it is still.

## Intent
A twin variant of neon-frame-forerun: still frame first and content after, but the camera is not fixed. It arcs continuously from a left-side view of the page to a right-side view, and all components drop down from the air while the rotation is running. The vital point is **simultaneous landing**: all components and text lift off on the same frame, land on the same frame, and their soft shadows disappear in sync. This is the grammar of a "whole entrance" (ruling: the staggered version was cut with "all components and text should drop down from the air at the same time"). Staggered drop-in belongs to the tour shot (graze-face-tour); a one-time reveal of a page must land all at once. The two rhythm semantics must not be mixed.

## Motion essentials
- Neon frame draw: a gradient neon frame races into shape in ~14f (same as neon-frame-forerun).
- View arc: rotateY +38° to -26° on a continuous arc (perspective origin moving 30% to 64% along with it to approximate a camera orbit), spanning the whole film.
- Simultaneous drop-in: all elements share one LAND moment (normalized ~0.52). They hover off the ground on the same frame, descend through the air on the same frame, and land on the same frame; FloatWrap same-shape soft shadows (blur/offset/opacity tied to height) all tighten in sync.
- A background group of neon tube frames sets the scene and gives way once the main panel settles.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Drop-in simultaneity | All elements lift and land on the same frame (zero stagger) | **Vital point**; any stagger reads as tour grammar (the ruling's exact wording is above) |
| View arc | rotateY +38° to -26°, perspective origin moving with it | Too small an arc reads as shake; rotating without dropping = spinning idle |
| Rotation × drop-in coupling | Drop-in window centered within the rotation travel | Dropping only after the rotation ends = two scenes; still rotating after landing = cannot close |
| Hover height / soft shadow | Same as graze-face-tour (100-180px, shadow tied to height) | Shadow not perceptible = not done (cumulative rulings) |
| Frame draw | ~14f race | Same as neon-frame-forerun |

## Known pitfalls
- Parameters passed two rounds of tuning on placeholder material. They are not a production final; on first real use, re-verify against real material.
- **Ruling on drop-in rhythm semantics** (this card and graze-face-tour are each other's counterexample): tour shot = staggered starts with overlapping parallel falls; whole-entrance shot = everything on the same frame. Choosing the wrong grammar gets cut on either side.
- Division of labor with neon-frame-forerun: that card has a fixed camera with staggered drop-in plus page light-up, three layers interlocked; this card has a rotating camera with everything landing on the same frame. Choose one per section; do not use them back to back (repeated frame language).
- The arc rotation is a perspective-origin approximation, not a real 3D camera orbit. At extreme angles the frame glow deforms a bit flat. If production needs a large-angle orbit, consider a real 3D scene.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/neon-frame-orbit-drop/
(NeonFrameForerunOrbit.tsx)
Source footage: no corresponding original segment
