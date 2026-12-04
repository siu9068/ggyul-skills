# Kits

Procedural three.js modules from viettranx/3dviz-pro-max (MIT, `../../licenses/3dviz-pro-max-LICENSE.txt`),
adapted so every moving part is a pure function of scene time (`../../references/seekable.md`). They are
authored creative starting points, not measured buildings, plants or creatures; nothing here certifies
construction, botany or anatomy. Upstream's blueprint records, proof harness, glTF heroes and Blender
export scripts are not vendored.

## Layout

```text
kit-core.js        material cache, seeded RNG (mulberry32), bevelled box, inset panel, pierced wall,
                   instanced scatter, socket and collider descriptors; re-exports the files below
kit-walk.js        gait maths (twoBoneIk, footCycle, routeStep) plus bakeWalk / walkAt
kit-surface*.js    optional T2 surface: seeded canvas albedo/normal/roughness, vertex AO, edge wear
kit-lod.js         THREE.LOD from built tiers, and a blockout proxy
primitives/        bevelled-box, inset-window, door-with-step, timber-frame, roof-tile-strip,
                   chimney, stairs, railing, sign
buildings/         timber-cottage, long-hall, watermill, round-tower, market-stall, stone-bridge
props/             barrel, crate, lantern-post, fence-run, cart, well, clothesline, signboard
nature/            tree-round, tree-conifer, rock-cluster, reeds
creatures/         biped-walker, quadruped-walker
```

No module may exceed about 200 lines or import anything outside `kit-core.js` and its siblings.

## Using a kit in a scene

Copy the whole `kits/` folder to `<hf project>/assets/3d/kits/` (keep the relative paths) and give the
composition an import map for the bare `three` specifier (SKILL.md, step 5). Then:

```js
import { create as cottage } from "./assets/3d/kits/buildings/timber-cottage.js";
const { group, sockets, colliders } = cottage({ width: 4.2, depth: 3.4, storeys: 1, seed: 1 });
scene.add(group);
```

Every module exports `create(params)` and returns `{ group, sockets, colliders }`:

- `group`: a `THREE.Group` centred on its footprint, `y = 0` on the ground, metres.
- `sockets`: `{ name, position_m, normal }` in the group's local space. Attach a sign or a lamp with
  `attach(group, sockets, name, child)` from `kit-core.js` instead of hand-placed coordinates.
- `colliders`: axis-aligned box descriptors, not render meshes. Video scenes rarely need them.

Moving parts take scene time, never a frame delta:

| Module | Call per frame | Setup |
|---|---|---|
| `buildings/watermill` | `renderAt(t)` turns the wheel hub | |
| `props/cart` | `renderAt(t, speed, distanceAt)` rolls the wheels | pass `distanceAt(t)` when the cart's travel is tweened |
| `nature/tree-round`, `tree-conifer` | `renderAt(t, amplitude)` sways the crown | |
| `nature/reeds` | `renderAt(t, strength)` bends each blade | |
| `creatures/*-walker` | `renderAt(t)` | `setRoute(points, loop)` then `bake(seconds, fps)` once |

`rock-cluster` and the static modules have no `renderAt`. `nature/*` also return
`instancing: { geometry, material, hueJitter }` to plant a field with one `InstancedMesh`.

## Colour, seeds and surfaces

`scatterInstances(geometry, material, placements)` builds the `InstancedMesh` on a white-based clone,
so an unjittered instance shows exactly the hex the module authored; keep `hue` for jitter only. Write
palettes in the colour you want to see, and map them to brief.md brand colours where the look allows.

`seed` picks a module's variation. Keep it fixed per scene and identical across ratio projects so 16:9
and 9:16 show the same object. `wearTint` and `jitterPlacement` require a stream from `seeded(n)`.

T2 surfaces (`buildKit(create, { tier: 'T2', surface: { families, seed, size } })` from `kit-core.js`)
draw seeded canvas textures and bake vertex occlusion at build time. That runs once in `buildReady`; at
1024 px per family it can take seconds, so check the build time on the first snapshot and lower `size`
when it is slow. `families` maps a palette hex to `wood`, `plaster`, `stone`, `roof-tile`, `metal`,
`fabric` or `fur`; unmapped colours stay flat and are listed in `info.surface.unmapped`.
