# Motion for a rendered scene

Adapted from anatomy `references/motion.md` (MIT, see `../licenses/anatomy-LICENSE.txt`). Upstream motion
is for a live figure on a web page: springs integrated per frame, a pointer, a keyboard, an idle tour.
A video scene has none of those. Here every value on screen is a function of the scene time `t`, so the
renderer can seek to any frame and get the same picture.

## The rule

`draw(t)` reads only `t`, constants baked by the build, and the helpers in `kit/tour.mjs`. Nothing is
carried from one frame to the next. `render_frames.mjs` proves it: its check opens a fresh page, jumps
the clock straight to frame N, and compares the hash with frame N of the stepped render.

Things that break the rule and how to replace them:

| Upstream habit | In a scene |
|---|---|
| `x += (target - x) * (1 - exp(-dt / tau))` each frame | `follow(t, keys, tau)` |
| A spring sub-stepped per frame toward a target | `spring(t, keys, { stiffness, damping })` |
| A spring toward a target that is itself moving (a plunger riding the block under it) | `integrate(t, 1 / 240, init, step)`: integrates from 0 every frame with a fixed step |
| `clock += dt; target = tourAt(clock)` | keys built from the cue times |
| `burst(clock - mainAt, ...)` with `mainAt` stored on an event | `pulse(t - CUES.x, rise, fall)` |
| `Math.random()` per frame | Random values made once at load. The renderer seeds `Math.random`, but its sequence still depends on how many frames called it |
| `IntersectionObserver`, pointer, keyboard, `prefers-reduced-motion`, readout `aria-*` | Leave them out |

The renderer's clock shim also drives `requestAnimationFrame`, `performance.now`, `Date.now`, timers and
CSS animations (the kit's `data-flow` dashes and `data-pulse` dots), so those are safe to use.

## Keys from cues

A key list is `[[time, value], ...]`: the first value holds from the start of the scene, each later
one becomes the target at its time. Cue times come from `scripts/cues.mjs` (narration words) and sit
about 0.1 s before the word, so the motion is already under way when the word is heard.

```js
const CARRIAGE = [[0, STOPS[0]], [CUES.block2, STOPS[1]], [CUES.block3, STOPS[2]]];
const x = spring(t, CARRIAGE, { stiffness: 90, damping: 2 * Math.sqrt(90) });
```

Choosing the response:

- `spring` with critical damping (`damping = 2 * sqrt(stiffness)`) arrives with no overshoot and no
  jump in velocity. Use it for carriages, doors, the camera. `stiffness` 60 to 120 settles in about
  0.5 to 0.8 s.
- `spring` below critical (upstream rig: 420 and 26) overshoots once. Use it only where the real part is
  springy: a plunger, a pin under a spring, a needle.
- `follow` jumps in velocity at each key. Use it for small parts the eye does not track.
- `held` for a value that switches (a lamp on or off, which drawer is lit).

## Camera

The isometric projection never changes. The camera is the SVG `viewBox`: a centre in design units and a
zoom, each through a critically damped `spring` on its own key list. Zoom 1 shows the whole machine. A
push-in to 1.6 to 2.2 on the part the narration names is the usual move; hold it at least 1 s. Lines keep
their width when zoomed because the kit draws them with `vector-effect: non-scaling-stroke`.

## Pacing

- One primary motion per beat. A second part may follow it, never start on its own at the same time.
- After a change the viewer needs about 0.5 s of stillness to read the new state before the next one.
- The last 0.3 s of the scene is settled, so the cut does not land mid-move.
- Every motion is the mechanism working: a block rises because the pin pushes it. No decorative spins.

## Shapes that change, explodes, depth

These carry over from upstream unchanged, with `t` in place of the loop clock:

- Rebuild only the paths whose shape changes (a coil compressing, a needle turning) in `draw(t)` with the
  inlined kit (`slabOf`, `coil`, `lineOnTop`), and write them with `setAttribute`. A frame should stay well
  under 50 ms of script.
- An explode is one key list per assembly (0 assembled, 1 apart) with start times staggered about
  35 ms in the order upstream gives (whoever is outside leaves first). Move with `translate` of the
  projected move vector times the value.
- Parts that move toward or away from the viewer re-sort each frame by `key + lift * value`, re-appending
  DOM nodes only when the order changed.
