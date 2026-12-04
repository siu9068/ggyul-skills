---
id: camera/tension-camera-moves
name: Tension camera moves
summary: Two emotional camera moves. bullet-time freezes the action and orbits it; pull-back isolates the subject by pulling away. The camera "feels" for the viewer instead of just "looking".
use: Camera language for emotional beats (awe or closure); complements the "showpiece big moves" of space-camera-moves. These two moves are small in action and heavy in emotion.
duration: "single move 5-6s (150-170f); at most 2 moves per film in total (each at most once)"
energy: 5
tags: [camera, bullet-time, pull-back, emotional-beat, closing]
---

> Energy: A high / B low, winding down

## Intent
The three space-camera-moves are showpieces that "shoot the page as a 3D object". These two are the opposite: the action itself is restrained, and all the force is in the emotional meaning. A says "this moment is worth stopping time to look at" (elements in motion are frozen while the camera circles to inspect). B says "in the end only this one thing remains" (while pulling back, the surroundings go dark layer by layer, and a single point hangs alone to close the film). Each move holds one emotional slot and is direct vocabulary at the storyboard stage for "what should the viewer feel in this section".

## Choosing between the two
| Move | How | Use for |
|----|------|------|
| A bullet-time-freeze-orbit | A chart freezes halfway through growing, together with the sparks spraying from the bar tops (sparks hang in midair, trails kept); the camera orbits the panel in a real 3D scene with rotateY sweeping 52° and back, then time resumes and the growth completes | The crowning moment of a core data point or chart; the "worth stopping the clock" slot |
| B pull-back-isolation | Pull back from a close-up of the glowing main card; 8 sibling cards go dark staggered by distance, the background sinks to black, and the lone card hangs in the center of the dark field | Closing; the curtain call of "the whole film was for this one number" |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A dual clock | Content animation runs on `eff` (integrated speed ramp: 8f smooth brake, freeze 52f, 8f resume); the camera runs on the real f | Essential: during the freeze the content must be visibly, completely still while the camera moves; each clock handles its own. A hard stop and hard start lose the variable-speed feel of bullet time |
| A orbit | preserve-3d scene with perspective 1800 (panel / sparks with z depth / grid floor / distant dot-grid wall): rotateY 0 to -52° (26f smooth), slow drift at the apex 12f, back to 0 (22f swift), while rotateX lifts 6° and the camera pushes in 160px | 50-55° is the minimum for "circling to look from the side"; >70° the panel turns into a sheet of paper and breaks; with no depth reference (single panel + flat color background) it does not read as the camera circling |
| A frozen motion | Spark trail length and counter rolling blur are computed from the content clock's speed | While frozen they keep their "in motion" shape: what freezes is an instant, not a still life |
| B pull-back | scale 2.2 to 0.62 / 110f Easing.out(cubic), origin locked to the main card center, laid out at 2.2× CSS zoom then scaled down | For the first 20f the main card still fills the frame, so the opening is already a close-up and needs no extra hold; close-up text enlarged with transform will blur (Q2) |
| B going dark | Sibling cards sorted by hypot distance; from frame 30 one card every 8f, within 16f opacity to 0 (EASE.out) + brightness to 0.3 + 5px defocus + sink to 0.97; background 60-110f cross-sinks from a bright soft-light base into a deep field with hue | Going dark from near to far = "the world collapsing outward into darkness"; random order reads as a glitch |
| B glow | Two layers of cool white box-shadow on the main card fade in 60-100f, with the lit top edge appearing in sync | The glow is the visual testimony of "only it remains"; it only works in sync with the background sinking to black |
| Ending | Hold >=30f after either move finishes (A keeps only a very slow breathing of the light; B 110-150f true stillness) | R1; move B is the film's period, give stillness 40f+, and a closing line can be added in screen space |

## Known pitfalls
- The demo was tuned on grayscale/placeholder assets. Parameters are a tuning starting point, not production-final; the first real use must re-verify with real assets.
- Move A, speed-ramp-freeze, and impact-feedback are all time manipulation; do not stack them in the same shot (the frame remaps fight each other). A's freeze is "stop so you can look" + camera movement; speed-ramp-freeze's freeze-frame is "stop to annotate". Choose by meaning, not by look.
- When B is placed at the end, following it with outro-group-photo-launch clashes (one closes, one opens up); pick one.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/tension-camera-moves/
(BulletTimeFreezeOrbit.tsx / PullBackIsolation.tsx)
