# Seekable 3D: what changed in the vendored code, and how to convert more

HyperFrames seeks every frame on its own, in any order, across workers. A 3D scene here is therefore
`renderAt(t)`: the same `t` gives the same pixels whatever was drawn before. The contract itself is not
repeated here. It lives in video-studio-motion and applies unchanged:

- Frame contract (draw from the seek, `buildReady`, `waitUntil`, no rAF or clocks):
  [shader-and-3d.md section 2](../../video-studio-motion/references/shader-and-3d.md#2-the-hyperframes-frame-contract)
  and section 3 for which post effects are allowed.
- Renderer setup (classic `WebGLRenderer`, `RoomEnvironment`, outlines):
  [section 9](../../video-studio-motion/references/shader-and-3d.md#9-classic-build-webglrenderer).
- Driving the camera and poses from time with a private paused GSAP timeline:
  [section 10](../../video-studio-motion/references/shader-and-3d.md#10-driving-3d-from-time).
- The clock mapping into a sub-composition (`buildReady`, scene timeline, `renderAt(tl.time())`):
  step 6 of [video-studio-motion/SKILL.md](../../video-studio-motion/SKILL.md).
- The seek check (two fresh pages, two seek orders, software renderer, `cmp`): step 8 of the same file,
  and [section 19](../../video-studio-motion/references/shader-and-3d.md#19-verify).

three is pinned to 0.186.1, the version video-studio-motion's demos pin (`library/demos/package.json`).
Upstream 3dviz-pro-max targeted 0.180; the kits and the sun rig were rendered on 0.186.1 by the smoke
test below. The other rigs and `post-stack.js` were not.

## Changes made to the vendored files

| File | Upstream | Here |
|---|---|---|
| `templates/kits/nature/tree-round.js`, `tree-conifer.js` | `sway(dt)` added `dt * rate` to a phase on every call | `renderAt(t, amplitude)`: `phase = phase0 + t * rate` |
| `templates/kits/nature/reeds.js` | `sway(dt)` accumulated `time += dt` | `renderAt(t, strength)` reads `t` directly |
| `templates/kits/buildings/watermill.js` | `animate(dt)`: `hub.rotation.y -= spin * dt` | `renderAt(t)`: `hub.rotation.y = -spin * t` |
| `templates/kits/props/cart.js` | `animate(dt, speed)` accumulated wheel phase | `renderAt(t, speed, distanceAt)`: angle = distance / radius, distance = `speed * t` or your own `distanceAt(t)` |
| `templates/kits/creatures/biped-walker.js`, `quadruped-walker.js` | `animate(dt)` stepped `routeStep` per frame | `setRoute(points)`, then `bake(seconds, fps)` once in setup, then `renderAt(t)` poses from the baked sample |
| `templates/kits/kit-walk.js`, `kit-core.js` | | added and re-exported `bakeWalk(state, seconds, fps, step)` and `walkAt(track, t)` |
| `templates/kits/kit-surface-ao.js` | `wearTint` and `jitterPlacement` defaulted to `random = Math.random` | the default throws; pass `seeded(n)` from `kit-core.js` |
| `templates/rigs/post-stack.js` | `render(dt)` passed the frame delta to `composer.render` | `render()` calls `composer.render(0)`, a fixed dt; anything that needs time takes a uniform set from `t` |
| `templates/models/physics-models.js` | `rk4Step` for a per-frame integrator | added `bakeDoublePendulum(state0, {seconds, dt})` and `pendulumAt(baked, t)` |
| `scripts/resolve.py` | `--related` failed on a neighbour that is not in the catalogue | lists such neighbours as `related_not_vendored` |
| `scripts/design-context.py` | blueprint, host probe and quality-brief options | removed (no blueprint records, no host ceiling under HyperFrames) |

Not vendored, because they only make sense in a live viewer: `rigs/camera-orbit-follow.js`
(OrbitControls with per-frame damping), the kit proof `_harness/` with `viewer-contract.js`,
`scripts/capture.py`, the rAF demand loop `examples/shared/render-loop.js`, the Vite scaffold, the glTF
heroes and their Blender scripts.

Left as is: `kit-surface.js` and `kit-surface-ao.js` call `performance.now()` only to report build time
in `info.ms`; it never reaches a pixel. `data/knowledge/style-profile/style-generative.json` names
`Math.random` only in its `never` list. `tests/test_catalog.py` greps the templates for any
`Math.random` call.

## Converting an upstream scene or a recipe's motion

Upstream scenes are interactive pages: a demand-driven rAF loop calls `update(dt)`, sliders change a
rate, buttons jump the state. Rewrite them as a function of `t`:

1. Find every value that accumulates (`x += dt * rate`, `days += dt * rate`, `phase += ...`). Replace it
   with its closed form from the scene start. The orrery's `update(dt){ days += dt * rate }` becomes
   `renderAt(t){ const days = DAY0 + t * RATE; ... }`, and Kepler positions are already pure
   (`keplerPosition` in `templates/models/physics-models.js`).
2. A rate that changes mid-scene: tween the model time itself on the private pose timeline
   (`pose.to(model, { days: 365, duration: 4, ease: "power1.inOut" }, 2.0)`), never the rate. The tween
   is seekable; an integrated rate is not.
3. Controls become timeline values. A slider's value, a selected item, a toggled overlay and a reset
   button are keys at absolute seconds on the pose timeline, placed on the narration word that names
   them.
4. Anything integrated (pendulums, n-body, particles with collisions, a walker's route) is baked once
   in `buildReady` at a fixed dt into arrays, then read at `t`:

   ```js
   import { bakeDoublePendulum, pendulumAt } from "./assets/3d/models/physics-models.js";
   const swing = bakeDoublePendulum([2.0, 0, 2.4, 0], { seconds: SCENE_DURATION, dt: 1 / 240 });
   function renderAt(t) {
     const [a1, , a2] = pendulumAt(swing, t);
     upperArm.rotation.z = a1; lowerArm.rotation.z = a2 - a1;
     renderer.render(scene, camera);
   }
   ```

   A walker (`create` from `kits/creatures/biped-walker.js`): `const w = create({ seed: 3 });
   w.setRoute(lane); w.bake(SCENE_DURATION, 60);` in setup, `w.renderAt(t)` per frame.
5. Every random choice comes from a seeded stream: `seeded(n)` from `kit-core.js` (mulberry32), or
   `rng(seed)` in `math-models.js`. A kit's own `seed` parameter picks its variation; keep it fixed per
   scene and per ratio so all ratios show the same object.
6. An algorithm walkthrough (heap sift-up, Dijkstra relaxation) is precomputed as a list of states with
   their start times; `renderAt(t)` finds the current step and eases between that step and the next.
   Never advance the algorithm inside `renderAt`.

## Smoke test

`tests/seek-smoke/run.sh <unpacked three@0.186.1 dir>` builds a throwaway HyperFrames project with one
kit (`nature/tree-round`), one rig (`lighting-sun`) and a `renderAt(t)` camera dolly, snapshots t=1.0
from two fresh pages that seek in different orders (0.5 then 1.0; 1.5 then 1.0) with
`--no-browser-gpu`, and compares the PNGs. It then mounts the same file as a sub-composition from root
t=1 (`mounted/`) and checks that root t=2 equals the standalone t=1 frame. Expected output:

```
SAME 021e2231018b7906 .../fwd/at-1s.png
MOVES t=0.5 differs from t=1.0
MOUNTED SAME root t=2 equals standalone t=1
```

A deliberate leak (the tree reading the previous seek's `t`) made the same check print DIFFERENT, so the
check does catch order-dependent state.
