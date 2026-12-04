---
id: transition/gradient-transition
name: Gradient transition
summary: The background moves smoothly between linear, radial and conic CSS gradients. Angle, color stops, center and radius are interpolated parameter by parameter, and a crossfade between segments changes the gradient type.
use: Continuous variation of an ambient base or chapter background color; a "living" background layer for static typography sections.
duration: "about 6.7s (200f@30fps; linear 0-2.3s, radial 1.9-4.4s, conic 3.9-6.7s)"
energy: 1
tags: [transition, background, gradient, ambient]
---

## Intent
A gradient is an animatable set of parameters, not a static image. Within one gradient type any parameter can be interpolated into a smooth change; across types a short crossfade joins them. Used as a background layer, it gives sections "without subject motion" a continuous layer of low-speed energy.

## Motion essentials
- Three layers each hold one gradient type. Only one layer leads at a time. The crossfade window is narrow (12-14f) and both layers are moving inside it.
- Linear segment (0-68f): angle 18 to 198 degrees (swift in-out). Three lightness-level color stops (64 to 40 to 7) interpolated in HSL space on all three channels (`mixH` lerps h/s/l separately, less gray than RGB). Spread the lightness so the direction of the bright band shows "the angle is sweeping".
- Radial segment (56-132f): center moves diagonally from (24%,72%) to (68%,38%) and the radius expands 48% to 80%. Outer ring near black, so the light spot seems to wander through the frame and come into focus.
- Conic segment (118-200f): A to B to C to A three-color wheel (purple / magenta / ice blue, same color at start and end), `from` rotating 0 to 250 degrees, slow start with a long-tail ease that slows down until it settles. Center placed behind and right of the subject (64%,54%); the outer ring and the text side are darkened further.
- **Paint on a small canvas**: the three gradient layers are drawn at 480x270, then `transform: scale(4)` to fill the frame. Upscaling at composite time softens naturally. The conic blur(9px) is done on the small canvas (about 36px at full resolution), so each frame costs 1/16 of a full-screen live blur. Grain is layered on top to prevent banding.
- Demo foreground: one large sentence per segment (180px), with verbs describing that segment's parameter motion (Bend light. / Focus it. / video-shotcraft wordmark + brand short line). Sentence changes land on the same beat as type changes. A mono note at the bottom reads out the gradient parameters being interpolated, live.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Segment window overlap | Each segment starts 12f before the previous segment ends | Overlap keeps both layers moving during the fade; without it you see "a still frame at the handover" |
| Crossfade | 56-68f / 118-132f (smooth in-out) | Widening it shows two gradient structures fighting on screen; a narrow fade with parameters moving together is the key to "changing type without taking a breath" |
| HSL interpolation | h/s/l lerped independently | When the hue difference is >180 degrees it goes the long way around (e.g. 340 to 160); add +360 to the start when you need the short path |
| Color stop lightness difference | linear light 64 / mid 40 / dark 7 | Under 20 lightness difference, the angle sweep cannot be read and only a flat color-changing base remains |
| Radial migration | Center moves diagonally + radius 48% to 80% | A fixed center with only the radius growing reads as "breathing", not "wandering" |
| Conic rotation | from 0 to 250 degrees (less than a full turn, ease-out long tail) | A full 360 degrees ends on the same frame as the start; use that for loops. For single playback leave a gap to avoid a "back where we started" feel |
| Color stop set | The same purple / magenta / ice blue set across all three segments | When switching to project colors keep the "light + dark" pairing structure; the radial outer ring must be dark (the precondition for the light spot to work) |

## Known pitfalls
- This is a background card: when putting typography or UI in the foreground, lay a dark scrim on the text side (the demo uses a linear darkening on the left plus an outer vignette), otherwise the bright colors in the conic segment eat the foreground contrast.
- In `radial-gradient(circle R ...)`, R only accepts a length. Writing `circle 45%` breaks the whole gradient and the segment renders pure black. Either convert a percentage radius to px (the demo treats the small canvas width 480px as 100%), or use `ellipse X% Y%`.
- Rewriting the CSS gradient string every frame triggers a repaint, not a composite. For large frames on low-end devices, measure it. Remotion server-side rendering does not have this concern.
- The conic segment uses a three-color loop (A to B to C to A). A seven-band rainbow wheel is a "show" effect; do not use it in branded scenes.
- Each of the three segments can be used on its own: just the linear segment (0-68f renormalized) is a minimal "angle sweep" base.

## Reference implementation
upstream: repos/video-shotcraft/demos/transition/gradient-transition/
(GradientTransition.tsx)
