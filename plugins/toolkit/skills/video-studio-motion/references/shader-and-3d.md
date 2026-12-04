# Shader and 3D craft for HyperFrames

Ported from kstost/script-to-motion (MIT, Copyright (c) 2026 sandboxwork), adapted to HyperFrames.

Light, focus, particles, shaped transitions and real 3D objects drawn on the GPU, inside a HyperFrames composition. Every picture is a function of the seek time `t`. The upstream effects were rendered and pixel-checked on three r186 (WebGL2 backend, headless Chromium, SwiftShader): 21 of 21 rendered, and determinism held exactly as classed in "Determinism classes". The HyperFrames contract is in the hyperframes skill: `references/runtimes.md`, `references/types/3d.md`, `references/path-tracing.md`. Where this page and that contract disagree, the contract wins; each such place says so.

`toolkit:video-studio-blender` renders device mockups and 3D titles as clips; it does not model or export GLB. A GLB loaded here comes from the user or a licensed source.

## Contents

1. When to use 3D or shaders
2. The HyperFrames frame contract
3. Determinism classes
4. FX setup (three WebGPU build, TSL post-processing)
5. Effect catalog
6. Recipes for the craft beats
7. GPU particles
8. Type, layers, transparency
9. Classic build (WebGLRenderer)
10. Driving 3D from time
11. Camera, light, materials
12. Text in 3D from glyph outlines
13. Glowing and dissolving type
14. Procedural illustration modules (SVG and canvas)
15. Shader and canvas pitfalls
16. Cost and render time
17. Path tracing
18. Vendoring three
19. Verify
20. Pitfalls that were actually hit

## 1. When to use 3D or shaders

| the beat needs | use |
|---|---|
| headlines, labels, charts, SVG, kinetic type | DOM/SVG with GSAP. Always the type layer |
| a modelled object that turns, opens, assembles | classic 3D (section 9), or the FX build if it should also glow, blur or ray |
| light as meaning: glow, rays, flare, focus, reflections; particle formations; shaped 3D transitions | FX build (section 4) |
| a few hundred dots or lines | canvas 2D drawn in the `hf-seek` listener. Cheaper than FX |
| bounced light, soft shadows, inter-reflections as the point of the shot | path tracing (section 17) |

Use 3D when the film earns it: an object or a set as the payoff, a product, a simulation that explains. One hero object beats a crowd. Product UI is never tilted into 3D; only generated content tilts.

A project uses one three.js build. Pick the classic `WebGLRenderer` build or the FX build (`three/webgpu` with TSL nodes) and keep it for every composition in the project. GLB loading, `mixer.setTime(t)`, finding nodes by name and the camera-from-time pattern work the same in both.

Shader demos in the technique library sit beside this page. Search with `node ../library/scripts/aimotion.mjs search <words>` and follow `../library/AIMOTION.md`: take the technique, never the demo's subject, scene, colours or layout.

| technique | demo id |
|---|---|
| domain-warped fBm, soft glow layers | 05-fbm-nebula |
| volumetric raymarching, baked distance field, Lipschitz check | 06-aurora-raymarch |
| SDF sphere tracing, a whole 3D scene in one shader | 07-sdf-planet |
| refraction caustics, multi-pass | 08-caustics |
| point sprites, HDR pipeline, 200k stars in one draw | 09-gpu-galaxy |
| MeshPhysicalMaterial transmission plus bloom | 13-glass-jellyfish |
| instancing thousands of parametric meshes | 14-instanced-coral |
| text sampling into particles, closed-form light trails | 17-hangul-particles |
| film post: halation pyramid, grain as dye clouds | 22-super8, 23-vhs |
| spotlight mask and depth-of-field focus pull | 131-spotlight-focus |
| product turntable: three-point light, PBR, contact shadow | 147-product-turntable |
| toon ramp, inverted-hull outline, stepped rim light | 149-toon-shading |
| noise-threshold dissolve with a glowing edge | 153-particle-dissolve |
| shadow-map raymarched volumetric light | 155-volumetric-light |
| relighting a flat picture from a height map | 162-relight |

## 2. The HyperFrames frame contract

The upstream skill drew from a player's `onFrame(t)` and recorded the screen in real time. HyperFrames seeks each frame on its own, in any order, across render workers. So:

- Draw only in an `hf-seek` listener, from `e.detail.time`. Set `data-duration` on the composition root.
- Never use `requestAnimationFrame`, `renderer.setAnimationLoop`, `THREE.Clock`, `getDelta()`, `getElapsedTime()`, `mixer.update(delta)`, physics stepping, `setTimeout`, or `scheduler.yield()` as a clock or a wait.
- Heavy setup (meshes, GLB parsing, shader compiles, a baked simulation) is one `window.__hf.buildReady["<key>"]` promise. Inside it, await library promises such as `renderer.compileAsync(scene, camera)`. During a render the clock is frozen and animation frames wait for a seek, and the first seek waits for every `buildReady` promise, so a setup that waits on a frame or on the clock never finishes.
- Async work in a seek (GPU submit, image decode) goes to `e.detail.waitUntil(promise)`, called synchronously in the listener. Queue each seek behind the previous one.
- Seed every random choice: a seeded hash of the index, never `Math.random()`.
- Simulate once at load into arrays, then look up the state at `t`.

```html
<div id="root" data-duration="12">
  <canvas id="gl"></canvas>              <!-- CSS: #gl { position:absolute; inset:0 } -->
  <h2 class="title">...</h2>             <!-- readable type stays DOM above the canvas -->
</div>
<script type="module">
  // setup and renderAt(t) as in section 4 or 9
  window.addEventListener("hf-seek", (e) => {
    e.detail.waitUntil(ready.then(() => renderAt(e.detail.time)));
  });
</script>
```

## 3. Determinism classes

Shaders read one uniform, `uTime`, set from `e.detail.time`. TSL's built-in `time`, `deltaTime` and `frameId` run on `performance.now()`. Upstream they kept moving while paused or seeking. In a HyperFrames render `performance.now()` is frozen to the seek time and does not move between seeks, so these nodes read a clock you do not control in any mode. Do not use them.

| class | meaning | measured upstream (seek t=1, 3, 1 / two fresh sequential runs) | rule here |
|---|---|---|---|
| A | pure function of t | identical / identical | use freely |
| A* | A under a condition | identical / identical | keep the condition (catalog) |
| B | reads an internal clock | differs / differs | forbidden. `film()` is not even in the build; use the grain recipe |
| C | keeps frame history | differs / identical | forbidden in HyperFrames (see below) |

Class C detail: `afterImage`, `motionBlur` and `traa` did not become bit-exact after a seek even with 1 to 90 warm-up frames. Their history render targets have no reset, and velocity's previous matrices follow `frameId`. Two fresh runs played in order were identical, which is why upstream allowed them in a continuous screen recording. HyperFrames conflict: frames render out of order and split across workers, so a history effect jumps where one worker's frames meet the next. Replace trails with closed-form trails (sample the position at `t`, `t - dt`, `t - 2dt` and draw them; see 17-hangul-particles), motion blur with the same idea, and TRAA with SMAA.

Also replace when porting official three examples: `oscSine(time)`, `Math.random()`, `scanlines(..., speed > 0)`. Upstream a checker flagged TSL `time`, `film(`, non-awaited setup, direct `renderer.render` and `renderer.compute` outside the frame function, class-C nodes and a missing render call. There is no such checker here; grep for those yourself before a render.

## 4. FX setup (three WebGPU build, TSL post-processing)

The FX build is `three/webgpu` with node materials and TSL post-processing nodes. Force the WebGL2 backend: a software WebGPU adapter loses its device and draws black frames with identical hashes. WebGPU was never verified upstream.

```js
import { THREE, TSL, FX } from "./lib/three-fx.js";   // one pinned local bundle, section 18
const W = 1920, H = 1080, FPS = 30;                   // the composition's size and fps
const canvas = document.getElementById("gl");
const renderer = new THREE.WebGPURenderer({ canvas, antialias: false, forceWebGL: true });
renderer.setSize(W, H, false);
const scene = new THREE.Scene();
scene.background = new THREE.Color("#05070c");        // effects need an opaque canvas, section 8
const camera = new THREE.PerspectiveCamera(35, W / H, 0.1, 100);
const uTime = TSL.uniform(0);                          // the only clock shaders read

const scenePass = TSL.pass(scene, camera);
scenePass.setMRT(TSL.mrt({ output: TSL.output, emissive: TSL.emissive }));   // add attachments only when an effect needs them
const beauty = scenePass.getTextureNode("output");
const emissive = scenePass.getTextureNode("emissive");
const viewZ = scenePass.getViewZNode();
const pipeline = new THREE.PostProcessing(renderer);  // use the class name of your pinned three version
pipeline.outputNode = FX.smaa(beauty.add(FX.bloom(emissive, 1.2, 0.4, 0)));

const computes = [];                                   // stateless computes f(index, uTime)
function renderAt(t) {
  uTime.value = t;
  // copy time-derived values into the scene here (section 10)
  for (const c of computes) { renderer.compute(c); renderer.compute(c); }   // WebGL2 shows compute one frame late
  pipeline.render();
}

window.__hf = window.__hf || {};
window.__hf.buildReady = window.__hf.buildReady || {};
const ready = (window.__hf.buildReady.fx = (async () => {
  await renderer.init();
  // build meshes, await GLBs and fonts here
  await renderer.compileAsync(scene, camera);
  renderAt(0);                                         // throwaway first frame inside setup
})());
```

| upstream `StageFX` | here |
|---|---|
| `await StageFX.create(canvas, { W, H, fov: 35, ... })` | the setup above inside a `buildReady` promise |
| `background: '#05070c'` (default `#000000`) | `scene.background`; opaque, section 8 |
| `environment: true` (RoomEnvironment for PBR and GLB materials) | `scene.environment` from `RoomEnvironment` through `PMREMGenerator` |
| `mrt: ['emissive', 'normal', 'metalrough', 'velocity']` | `scenePass.setMRT(...)` with only the attachments the chosen effects read |
| `shadows: true` (godrays) | `renderer.shadowMap.enabled = true`, light `castShadow` |
| `fx.render(t)` | `renderAt(t)` in the seek: set `uTime`, run computes twice, render the chain |
| `fx.output = node` | `pipeline.outputNode = node`. Wrap the chain in `FX.smaa(...)` yourself; renderer antialias is off |
| `fx.addCompute(node)` | push to `computes`; stateless, runs twice per frame |
| `fx.uTime` | `uTime` |
| `fx.beauty`, `fx.depth`, `fx.viewZ`, MRT nodes | `scenePass.getTextureNode(...)`, `getViewZNode()` |
| `await fx.textTexture(text, { font, color })` | section 8 |
| `StageFX.loadGLB`, `.mixer`, `.byName` | section 9 |

Materials are node materials: `MeshStandardNodeMaterial`, `MeshPhysicalNodeMaterial`, `MeshBasicNodeMaterial`, `SpriteNodeMaterial`, with `colorNode`, `emissiveNode`, `positionNode`, `opacityNode`, `scaleNode`. GLB materials convert automatically. Plain `MeshStandardMaterial` also renders.

## 5. Effect catalog

`ms` is the relative cost per frame at 960x540 on the software renderer, frame presented. A GPU is far faster; the ratios hold. 1080p costs about 2 to 3.5 times as much. `n` is the node so far.

| effect | class | ms | call (`FX.*`, inputs) | notes |
|---|---|---:|---|---|
| base | A | 60 | `beauty` | |
| bloom | A | 71 | `beauty.add(FX.bloom(emissive, strength, radius, threshold))` | selective through the emissive MRT; `FX.bloom(beauty, .8, .3, .9)` for HDR highlights. Half resolution internally |
| chromaticAberration | A | 55 | `FX.chromaticAberration(n, strengthU, TSL.vec2(.5,.5), 1.1)` | subtle at 1.0; spike it on a word |
| rgbShift | A | 55 | `FX.rgbShift(n, 0.006, angle)` | |
| gaussianBlur | A | 116 | `FX.gaussianBlur(n, radius, sigma, { resolutionScale })` | |
| hashBlur | A | 118 | `FX.hashBlur(n, TSL.float(0.02))` | |
| radialBlur | A | 88 | `FX.radialBlur(TSL.convertToTexture(n), { count: TSL.int(32), exposure: TSL.float(1) })` | light rays; default exposure 5 blows out |
| dof | A | 195 | `FX.dof(n, viewZ, focusU, focalLength, bokehU)` | world units; uniforms give focus pulls |
| transition | A | 67 | `FX.transition(beauty, TSL.pass(sceneB, cam), TSL.texture(mask), mixU, threshold, 1)` | mix 1 = A, 0 = B; both scenes render that frame |
| lensflare | A | 202 | `FX.lensflare(bloomNode, { threshold })` then `FX.gaussianBlur(flare, 8)` | input is the bloom result |
| outline | A | 63 | `FX.outline(scene, camera, { selectedObjects, edgeThickness })` | add `visibleEdge * colour` to beauty; the official pulse uses `time`, use `uTime` |
| godrays | A | 75 | `FX.depthAwareBlend(b, FX.godrays(depth, cam, light).getTextureNode(), depth, cam, {...})` | shadows on, light `castShadow`; needs occluders |
| ssr | A | 138 | `b.add(FX.ssr(b, depth, normal, { metalnessNode: metalrough.r, roughnessNode: metalrough.g }).rgb)` | MRT `normal`, `metalrough` |
| ao (GTAO) | A | 87 | `FX.ao(depth, normal, camera)` | subtle contact shadow on lit surfaces |
| sobel, sepia, sharpen, dotScreen | A | 41 to 56 | `FX.sobel(n)` ... | dotScreen turns dark scenes white |
| pixelationPass | A | 29 | `FX.pixelationPass(scene, cam, 6, .3, .4)` | its own pass |
| scanlines plus vignette | A* | 59 | `FX.vignette(FX.scanlines(n.rgb, .3, count, TSL.float(0)), .5)` | speed 0 |
| fxaa | A | 60 | `pipeline.outputColorTransform = false; FX.fxaa(TSL.renderOutput(n))` | sRGB input |
| smaa | A | 71 | `FX.smaa(n)` | the default AA |
| grain | A | 48 | section 6 | replaces `film()` |
| particles (TSL) | A | 495 | `SpriteNodeMaterial.positionNode = f(instanceIndex, uTime)` | 20k additive sprites; overdraw is the cost |
| particles (compute) | A* | 617 | compute node in `computes` | runs twice per frame |
| text in 3D | A | 49 | text texture, section 8 | |
| motionBlur | C | 162 | `FX.motionBlur(b, velocity)` | forbidden here |
| afterImage | C | 53 | `FX.afterImage(n, damp)` | trails, not motion blur. Forbidden here |
| traa | C | 66 | `FX.traa(b, depth, velocity, cam)` | temporal AA. Forbidden here; use smaa |

## 6. Recipes for the craft beats

Plan one primary effect per beat, plus one or two supporting ones. The effect must say something the narration says. Keep beat times in one constants object taken from the narration timing, so a re-take re-times the shaders too.

```js
const { uniform, float, vec4, rand, fract, floor, uv, mix, convertToTexture, int } = TSL;
const uGlow = uniform(0), uSlam = uniform(0), uRays = uniform(0), uBokeh = uniform(0), uGrain = uniform(0);
const focused = FX.dof(beauty, viewZ, uniform(4), float(3), uBokeh);
const lit = convertToTexture(focused.add(FX.bloom(emissive, uGlow, 0.4, 0)));
const rays = mix(lit, FX.radialBlur(lit, { count: int(32), exposure: float(1) }), uRays);
const slam = FX.chromaticAberration(rays, uSlam, TSL.vec2(0.5, 0.5), float(1.1));
const n = rand(fract(uv().add(floor(uTime.mul(FPS)).mul(0.1271))));   // grain locked to the frame number
pipeline.outputNode = FX.smaa(vec4(slam.rgb.add(n.sub(0.5).mul(uGrain)), 1));
// in renderAt(t): k = fx state at t (section 10); uGlow.value = k.glow; uSlam.value = k.slam; ...
```

The same grain in raw GLSL, for a hand-written WebGL2 pass:

```glsl
float n = fract(sin(dot(uv + floor(uTime * uFps) * 0.1271, vec2(12.9898, 78.233))) * 43758.5453);
col += (n - 0.5) * uGrain;
```

- Glow on the hero word or object: `emissiveNode` on the hero only, plus `bloom(emissive)`. Tween glow 0 to 1.4 to 0.6, starting 0.1 s before the word. The background stays clean (selective bloom).
- Impact slam (warning word, big number): slam 0 to 3 to 0 in about 0.35 s on the word, plus a 2 to 4 px DOM camera shake. One or two per video. Never full-frame flashes (W3C flash thresholds).
- Light rays as a transition: rays up to 0.5 over 0.5 s before the cut, down after. The bright centre becomes the next scene's focal point (a position match cut).
- Focus pull to what is named: a focus-distance uniform tweened to the named object's distance; bokeh 0 to 2.5. Keep DOM headlines out of it; they sit above the canvas and stay sharp.
- Shape-mask transition between two 3D scenes: `FX.transition(beauty, TSL.pass(sceneB, cam), TSL.texture(mask), uMix, 0.15, 1)` with `mask` a `CanvasTexture` of the shape that links the scenes (a circle, the logo, a word). Tween `uMix` from 1 to 0.
- Lens character: `lensflare(bloom)` on one hero shot; `vignette` plus grain as a quiet finish.
- Data as light: counters and bars stay DOM. The GPU adds a glint: a bright emissive bar edge plus bloom.

## 7. GPU particles

Formation model (seekable): per particle a start `A`, a target `B`, and a delay `d` from `hash(instanceIndex + k)`. `q = smoothstep(clamp((uTime - tStart - d) / dur))`; `pos = mix(A, B, q) + wobble(uTime) * (1 - q)`. Feed beat times as uniforms so a narration re-take re-times the particles.

```js
const { instanceIndex, hash, float, vec3, cos, sin, clamp, mix, smoothstep, shapeCircle, uniform, color } = TSL;
const N = 20000, h = (k) => hash(instanceIndex.add(k)), tGather = uniform(BEATS.gather);
const A = vec3(h(1), h(2), h(3)).sub(0.5).mul(14);
const ang = h(4).mul(6.283), B = vec3(cos(ang).mul(2.4), sin(ang).mul(2.4), 0);   // ring; or points sampled from a logo
const q = smoothstep(0, 1, clamp(uTime.sub(tGather).sub(h(5).mul(1.2)).div(2.2), 0, 1));
const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
m.positionNode = mix(A, B, q); m.colorNode = color(0x7fc8ff); m.opacityNode = shapeCircle().mul(0.8); m.scaleNode = float(0.05);
const pts = new THREE.Sprite(m); pts.count = N; pts.frustumCulled = false; scene.add(pts);
```

Targets from a shape: sample points from an SVG path, a logo or rasterised text at build time into a `TSL.instancedArray` or `attributeArray`. Simulations that read last frame's velocity are class C; in HyperFrames bake them at load into arrays and look up `t` instead. 09-gpu-galaxy and 17-hangul-particles in the library are the hand-written WebGL2 versions of this model.

## 8. Type, layers, transparency

- Readable text stays DOM above the canvas (split text, highlights, captions): sharp at 4K, untouched by blur or chromatic aberration.
- Effects need an opaque canvas. SMAA and the post nodes write alpha 1, and glow cannot blend correctly over DOM. Measured: with no background the DOM showed through only for the raw beauty pass. Give the scene the composition's background colour and put the art-direction background in the WebGL scene (colour, gradient plane, particles). A transparent canvas means output is the raw beauty pass, no post.
- Text in 3D as a texture: load the glyphs before drawing. Web fonts split by `unicode-range` load only glyphs the page has used; without the await the canvas drew tofu boxes (measured).

```js
async function textTexture(text, font = "700 120px Pretendard", fill = "#ffffff") {
  await document.fonts.load(font, text);
  const c = document.createElement("canvas"), g = c.getContext("2d");
  g.font = font; const w = Math.ceil(g.measureText(text).width) + 40, px = parseInt(font.split(" ")[1]);
  c.width = w; c.height = Math.ceil(px * 1.4);
  g.font = font; g.fillStyle = fill; g.textBaseline = "middle"; g.fillText(text, 20, c.height / 2);
  const texture = new THREE.CanvasTexture(c); texture.colorSpace = THREE.SRGBColorSpace;
  return { texture, aspect: c.width / c.height };
}
```

Call it inside the `buildReady` promise.

## 9. Classic build (WebGLRenderer)

The classic build is `WebGLRenderer` with `GLTFLoader`, `RoomEnvironment` and `OutlineEffect`. Upstream wrapped it as `Stage3D` with these options; set them directly:

| option | default upstream | here |
|---|---|---|
| `background` | transparent, the page background shows | `new WebGLRenderer({ alpha: true })`, no `scene.background` |
| `environment: true` | soft studio light | `RoomEnvironment` through `PMREMGenerator` into `scene.environment` |
| `exposure` | 1 | `renderer.toneMappingExposure` |
| `outline` | false; comic ink outlines | render through `new OutlineEffect(renderer, { defaultThickness: 0.004 })` |

```js
window.__hf.buildReady.cup = ready = (async () => {
  const gltf = await new GLTFLoader().loadAsync("assets/cup.glb");   // from toolkit:video-studio-blender
  scene.add(gltf.scene);
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(3, 5, 4); scene.add(key);
  mixer = gltf.animations.length ? new THREE.AnimationMixer(gltf.scene) : null;
  if (mixer) for (const clip of gltf.animations) mixer.clipAction(clip).play();
  handle = gltf.scene.getObjectByName("Handle");     // nodes keep their Blender object names
  await renderer.compileAsync(scene, camera);
  renderAt(0);
})();
```

Upstream embedded GLBs as base64 scripts because Chrome refuses ES modules and `fetch()` on `file://`. HyperFrames serves project files, so load GLBs from `assets/` with `loadAsync` inside setup. Upstream rendered at the on-screen resolution capped at 3x; here size the buffer once to the composition's pixel size.

## 10. Driving 3D from time

State is a function of `t`. Keep the camera and object poses in plain objects, tween them on a private paused GSAP timeline at absolute seconds, and in the seek listener seek that timeline to `t`, copy the values into the scene and render. Do not register this private timeline with HyperFrames, and do not let it animate a property that the composition's timeline also animates.

```js
const cam = { a: -0.5, h: 1.3, d: 4.4 };                  // orbit angle, height, distance
const cupPose = { spin: 0, lift: 0 };
const pose = gsap.timeline({ paused: true });
pose.to(cam, { a: 0.7, d: 3.4, duration: 4, ease: "power2.inOut" }, 2.0);
pose.to(cam, { h: 3.4, d: 1.6, duration: 1.4, ease: "power3.inOut" }, BEATS.lookDown - 0.2);
pose.to(cupPose, { lift: 0.2, duration: 0.6, ease: "back.out(2)" }, 6.5);

function renderAt(t) {
  pose.seek(t, false);
  if (mixer) mixer.setTime(t);                            // glTF clips sampled at t
  gltf.scene.position.y = cupPose.lift;
  camera.position.set(Math.sin(cam.a) * cam.d, cam.h, Math.cos(cam.a) * cam.d);
  camera.lookAt(0, 0.42, 0);
  renderer.render(scene, camera);                         // or outline.render(...) / pipeline.render()
}
```

To start a clip at a beat instead of t=0: `mixer.setTime(Math.max(0, t - BEATS.open))`. Use a seeded hash for placement, never `Math.random()`.

Recipes:

- Turntable reveal: object scale 0 to 1 with `back.out` at the beat, a slow orbit over the whole scene. HyperFrames prefers a dive: fly through or into the hero object rather than orbiting it; one dive is worth ten turns. Use the orbit for a short product beat.
- Dolly to a detail: tween `d` and a `{x, y, z}` look-at target object to the part the narration names, 0.2 s before the word.
- Exploded view: tween each part's position outward from the root (parts found with `getObjectByName`). Cutaways, exploded views and chapters with one caption line each, plus labels with real numbers, turn a simulation into an explanation.
- 3D plus 2D: headlines stay DOM over the canvas. Let a 3D object hold a DOM label by projecting a point in `renderAt`: `const p = obj.getWorldPosition(new THREE.Vector3()).project(camera); label.style.transform = \`translate(${(p.x + 1) / 2 * W}px, ${(1 - p.y) / 2 * H}px)\``. This writes the label's transform from the seek listener, so no GSAP tween may own that property.
- Comic look: `OutlineEffect` plus flat colours (roughness 0.6 to 0.9); optionally swap materials for `MeshToonMaterial` with the same colour. 149-toon-shading has the stepped ramp and inverted-hull outline.
- Primitives without Blender: `new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0xf2604c, roughness: 0.4 }))`.

## 11. Camera, light, materials

- Upstream default: `RoomEnvironment` plus one directional key flatters PBR materials; add a rim light from behind for silhouettes.
- HyperFrames guidance on top: a warm key, a cool rim, a dark environment with two or three soft strips. Turn the environment, not the object, so highlights sweep across it. Put a contact shadow under the object. 147-product-turntable has the three-point setup.
- Bloom eats detail: keep it to the brightest points. Glossy metal under a low light gives white streaks: roughness about 0.45 or more, environment intensity about 0.5.
- Upstream kept backgrounds in the DOM with a transparent canvas so colour escalation still worked. That holds for the classic build without post. With FX post the canvas must be opaque (section 8).
- Size the camera to the subject. At `fov: 30` on 16:9 the visible width is about 0.95 times the distance.

## 12. Text in 3D from glyph outlines

Solid letters with sides, bevels and real light. Upstream produced outlines with its own `text_to_paths.mjs` from SIL OFL 1.1 catalogue fonts. That tool is not part of this pipeline: produce the outlines at build time with any font-to-path step (for example SVG path data parsed with three's `SVGLoader.createShapes`), in this shape, centred on the line, y up, in glyph px: `[{ outer: [[x, y], ...], holes: [[[x, y], ...], ...], glyph, ch }]`. Tested upstream with "심해 10,935m" (Pretendard 900) and "HADAL" (Black Han Sans) in both builds.

```js
const PX = 1 / 100;                                        // glyph px to world units (200 px type is about 2 units)
const toShape = (p, cx = 0, cy = 0) => {
  const s = new THREE.Shape(p.outer.map(([x, y]) => new THREE.Vector2((x - cx) * PX, (y - cy) * PX)));
  for (const h of p.holes) s.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2((x - cx) * PX, (y - cy) * PX))));
  return s;
};
const EXT = { depth: 0.42, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.03, bevelSegments: 3, curveSegments: 1 };
const face = new THREE.MeshStandardMaterial({ color: 0x59f3e0, roughness: 0.32, metalness: 0.1 });
const side = new THREE.MeshStandardMaterial({ color: 0x0c5f6b, roughness: 0.45, metalness: 0.35 });
const geo = new THREE.ExtrudeGeometry(shapes.map((p) => toShape(p)), EXT);
geo.translate(0, 0, -EXT.depth / 2);                      // pivot in the middle of the depth
const word = new THREE.Mesh(geo, [face, side]);            // ExtrudeGeometry groups: 0 caps (face), 1 sides
scene.add(word);                                           // key light plus a cool rim light from behind
```

Strokes and jamo flying apart: one mesh per piece (an outline with its holes: a jamo, a stroke, a digit), its geometry centred on the piece so it spins in place. Motion is closed-form in `t`, so seeking is exact.

```js
const hash = (i, k) => { let x = Math.imul(i * 31 + 7 ^ Math.imul(k, 0x9e3779b1), 0x85ebca6b); x ^= x >>> 13; x = Math.imul(x, 0xc2b2ae35); return ((x ^ (x >>> 16)) >>> 0) / 4294967296; };
const easeOut = (k) => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 3);
const parts = shapes.map((p, i) => {
  const xs = p.outer.map((q) => q[0]), ys = p.outer.map((q) => q[1]);
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
  const g = new THREE.ExtrudeGeometry(toShape(p, cx, cy), EXT); g.translate(0, 0, -EXT.depth / 2);
  const m = new THREE.Mesh(g, [face, side]); bits.add(m);  // bits: a Group shown while the word is in pieces
  const h = (k) => hash(i, k);                             // per-piece random, the same on every seek
  return { m, home: new THREE.Vector3(cx * PX, cy * PX, 0), delay: h(7) * 0.35,
    v: new THREE.Vector3((h(1) - 0.5) * 4 + cx * PX * 0.9, (h(2) - 0.5) * 4, 1 + h(3) * 5),   // outward and toward camera
    spin: new THREE.Vector3((h(4) - 0.5) * 9, (h(5) - 0.5) * 9, (h(6) - 0.5) * 6) };
});
const fly = (tau) => (tau <= 0 ? 0 : (1 - Math.exp(-1.4 * tau)) / 1.4);   // burst, then drift (drag)
function placeParts(t) {                                   // call from renderAt(t)
  word.visible = t < tSplit; bits.visible = !word.visible;
  for (const P of parts) {
    const max = tBack - tSplit - P.delay;                  // out at tSplit, the same path backwards at tBack
    const tau = Math.max(0, t < tBack ? t - tSplit - P.delay : max * (1 - easeOut((t - tBack - P.delay * 0.6) / 1.4)));
    P.m.position.copy(P.home).addScaledVector(P.v, fly(tau));
    P.m.rotation.set(P.spin.x * tau * 0.18, P.spin.y * tau * 0.18, P.spin.z * tau * 0.18);
  }
}
```

- Size the camera to the line. A 1262 px line is 12.6 units wide; at `fov: 30` on 16:9 a distance of about 22 frames it with margin (at 15 it ran off both edges).
- Cost is set by the outline resampling (px between points). At a step of 4 px, "심해 10,935m" was 7.8k triangles flat-sided and 31.5k with a 3-segment bevel. Use a step of 4 to 6 for 3D; JS per frame stayed at or under 0.4 ms.
- Readable copy stays DOM above the canvas; a split-text subtitle worked unchanged over the WebGL layer.
- Merge overlapping contours before extruding. Variable fonts such as Pretendard keep overlapping contours (4 overlapping piece pairs in "심해 10,935m", 9 in "깊은 바다"); each piece's bevel ridge shows through the other as hairline seams inside letters (ㅅ, ㅎ, ㅐ). Either merge, or turn the bevel off.

## 13. Glowing and dissolving type

Two recipes tested upstream in the FX build (WebGL2, SwiftShader): extruded glyph outlines with an emissive light band, and a text texture that ripples and then burns away. Both are class A (uniforms from time-derived values plus `uTime`); stills shot in two different seek orders were byte-identical.

Glowing solid letters with a light sweep. Node materials whose emissive feeds selective bloom:

```js
const { uniform, float, color, abs, smoothstep, positionLocal } = TSL;
const geo = new THREE.ExtrudeGeometry(shapes.map((p) => toShape(p)),
  { depth: 0.5, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.035, bevelSegments: 3, curveSegments: 1 });
geo.translate(0, 0, -0.25);
const uGlow = uniform(0), uSweep = uniform(-6), uBloom = uniform(0.5);
const band = smoothstep(float(0.9), float(0), abs(positionLocal.x.sub(uSweep)));   // 1 at the band centre (world units)
const faceM = new THREE.MeshStandardNodeMaterial({ color: 0x0b2c44, roughness: 0.35, metalness: 0.4 });
faceM.emissiveNode = color(0x59f3e0).mul(uGlow.add(band.mul(2)));
const sideM = new THREE.MeshStandardNodeMaterial({ color: 0x061a2a, roughness: 0.5, metalness: 0.6 });
sideM.emissiveNode = color(0x59f3e0).mul(band.mul(0.6));
scene.add(new THREE.Mesh(geo, [faceM, sideM]));          // groups: 0 caps, 1 sides
pipeline.outputNode = FX.smaa(beauty.add(FX.bloom(emissive, uBloom, 0.45, 0)));
const k = { glow: 0, sweep: -6, bloom: 0.5 };
pose.to(k, { glow: 0.35, bloom: 0.9, duration: 0.6, ease: "power2.out" }, T0 + 0.3);
pose.fromTo(k, { sweep: -6 }, { sweep: 6, duration: 1.6, ease: "power1.inOut", immediateRender: false }, T0 + 1);
// renderAt(t): pose.seek(t, false); uGlow.value = k.glow; uSweep.value = k.sweep; uBloom.value = k.bloom; ...
```

Text that ripples, then burns away (a hot edge eats the letters along a fixed noise field):

```js
const { vec2, vec3, uv, texture, sin, step, mx_noise_float } = TSL;
const { texture: tex, aspect } = await textTexture("심해의 빛", "900 170px Pretendard", "#ffffff");
const uRip = uniform(0), uDis = uniform(0);
const p = uv();
const wob = vec2(sin(p.y.mul(26).add(uTime.mul(3.2))).mul(0.012), sin(p.x.mul(17).add(uTime.mul(2.1))).mul(0.008)).mul(uRip);
const tc = texture(tex, p.add(wob));                                                  // under-water ripple
const n = mx_noise_float(vec3(p.x.mul(aspect * 5), p.y.mul(5), float(1.7))).mul(0.5).add(0.5);   // 0 to 1, fixed
const keep = step(uDis, n);                                                           // uDis 0 to 1 burns it away
const edge = smoothstep(uDis.add(0.07), uDis, n).mul(keep).mul(step(0.001, uDis));
const m = new THREE.MeshStandardNodeMaterial({ transparent: true, depthWrite: false, roughness: 1, metalness: 0 });
m.colorNode = vec3(0);                                                                // self-lit: all light is emissive
m.emissiveNode = tc.rgb.mul(0.85).add(color(0xff8a4c).mul(edge).mul(4)).mul(tc.a).mul(keep);
m.opacityNode = tc.a.mul(keep);
scene.add(new THREE.Mesh(new THREE.PlaneGeometry(aspect * 2.4, 2.4), m));
// uRip 0 to 1 on the line about water; uDis 0 to 1 (power1.in, about 1.8 s) when it vanishes; 1 to 0 materialises it
```

- Glyph outlines (vector) for anything with depth; a text texture (raster) for effects on flat text. The texture's sharpness is its font size: 170 px on a 2.4-unit plane held up at 1080p.
- Keep a base glow low (about 0.35) so a sweep still reads; save strong bloom for the one glow beat.
- Readable copy stays DOM above the canvas; these are for the hero line. 153-particle-dissolve adds shadows that dissolve with the surface and particles born at the threshold.

| symptom | cause | fix |
|---|---|---|
| dissolved text still glowed as a blurry ghost of the whole line | the `emissive` MRT attachment ignores opacity; bloom read the full text | multiply `emissiveNode` by the same mask as `opacityNode` |
| text plane unreadable, letters lost in their own halo | white emissive 1.0 plus bloom strength 1.1 with threshold 0 | emissive about 0.85 and bloom about 0.45 for text |
| the light sweep didn't read | base glow 0.9 already saturated the face under bloom | base glow about 0.35, band times 2 on top |

## 14. Procedural illustration modules (SVG and canvas)

When a piece needs more than a few shapes (characters, creatures, vehicles, machines, maps, landscapes), draw it as a module instead of inlining long SVG. Every module is drawn from scratch for this video: no traced, downloaded or imported artwork, icons or map data, and no imitation of existing characters or a recognisable artist's style. The composition's timeline owns when and where; the module owns what it looks like and how it moves inside itself.

```js
const whale = {
  build(el, opts = {}) {            // el: an existing <svg viewBox="..."> or <g>
    el.innerHTML = `...`;           // all markup; shared gradients and filters registered once
    const tail = el.querySelector(".tail");
    return {
      animate(t, state = {}) {      // pure function of t and state: only sets attributes of its own nodes
        tail.setAttribute("transform", `rotate(${(8 * Math.sin(t * 2.1)).toFixed(2)} 760 130)`);
      },
    };
  },
};
```

- Coordinate contract. The container (its `viewBox`, or the `<g>` origin) is fixed by the timeline. Write down the anchors the timeline relies on ("lamp lens at (-178, 29)", "skid bottom y = 72") and keep them. Classes the timeline tweens (`.rays`, `.cracks`) are part of the contract too, with the same element types (DrawSVG needs stroked paths; no dasharray).
- Ids are global in the document: prefix every id per file (`vehA-`, `crB-`) and register shared defs once in one hidden `<svg>`.
- Outer and inner motion. The timeline owns the container's position, scale and opacity; the module owns everything inside. Never both on the same node. HyperFrames enforces the same: two timelines must not animate the same property of one element, and a scene's timeline cannot reach elements outside its file.
- Canvas helpers for crowds (hundreds of items per frame) are plain functions, `drawPerson(ctx, x, y, h, color, variant)`, at most 4 path ops each.
- `animate(t, state)` gives the same DOM for the same `t` and `state`, whatever was called before: no `Math.random`, `Date` or timers, no values accumulated across calls, no "write only if it changed" cache that can skip a needed write after a seek. Procedural detail (rocks, rivets, spots) comes from a seeded PRNG in `build()`.
- Budget: about 40 attribute writes per module per frame at most; recomputing a few small paths is fine. Keep each module under about 400 nodes.
- No SVG blur filters on anything that changes per frame (repaint cost). Glows are radial gradients whose radius and opacity you animate. Static filters on static parts are acceptable.
- Call `animate(e.detail.time)` from the `hf-seek` listener, guarded by the time range when the scene is on screen; dozens of modules animating off-screen add up. Call `build()` before any tween targets the module's parts.
- Check determinism by comparing DOM state after returning to a first `t`, not pixels: Chromium repaints only changed regions, so identical DOM can pixel-diff.

| symptom | cause | fix |
|---|---|---|
| a weight drifted 4 px off its rope after scaling | GSAP scaled an SVG `<g>` around its bbox top-left | bake the scale into the markup or set `svgOrigin` |
| a pressure bulge beside a finger read as ears | procedural detail detached from the silhouette | effects hug the shape; review at 2x scale |
| cartoon clouds with outline arcs and flat bases | hand-drawn outline shapes for something soft | soft puffs (radial gradients) piled irregularly, no outlines |

## 15. Shader and canvas pitfalls

From `../library/AIMOTION.md` and the HyperFrames 3D notes:

- `pow` with a negative base is NaN on real GPUs. Write a square as `x * x` and guard the base with `max(x, 0.0)`.
- One NaN pixel turns a whole frame black through bloom, or spreads through bloom and blur as flicker. Clamp every value that can divide by zero.
- Elements on a hash grid sum the surrounding 3x3 cells, or they clip at cell edges.
- Do not repeat `closePath` on a big path with thousands of subpaths.
- Reset 2D context state every frame (`lineCap`, `setLineDash`, `globalAlpha`, `globalCompositeOperation`, `filter`, transform).
- Noise must be a fixed field indexed by position and `uTime`, as in the dissolve recipe (`mx_noise_float` of a constant third coordinate) or the grain recipe (hash of the frame number). TSL `hash(instanceIndex + k)` gives per-instance randomness that is the same on every seek.

## 16. Cost and render time

Upstream recorded the screen in real time, so a dropped frame was in the video. HyperFrames renders frame by frame and never drops one, but a frame that takes too long to draw slows every render. Profile the heaviest moment once.

- One heavy effect per beat: dof, lensflare, ssr, godrays, 20k or more particles. Lower internal resolution first: `bloom` is half resolution by default; `gaussianBlur({ resolutionScale })`; `scenePass.setResolutionScale()`.
- Keep triangles under about 100k on screen and one canvas per scene at most.
- Hide 3D scenes you are not in, and skip the render call when the canvas is hidden; for long stretches this matters most with heavy scenes.
- Upstream offered a `?fxq=0.75` quality switch for slow machines and capped FX at 2x DPR. Here expose a resolution scale as a composition variable if needed, and keep it fixed for the whole render. Never change quality mid-render.
- GPU time cannot be measured without a GPU. Without one, Chrome draws WebGL in software (SwiftShader): slower, same picture. SwiftShader "GPU stall" console notes are noise.

## 17. Path tracing

Use it when bounced light, soft shadows or inter-reflections are the point of the shot; it costs many times the raster time (75 times the export time in the HyperFrames measurement). Start from `npx hyperframes init <dir> --example path-traced-3d`, preview in raster, and export once with `--variables '{"renderer":"path","samples":64}'`. The contract (seeded `Math.random` during setup, `tracer.renderDelay = 0`, fixed sample count per seek, fixed lights and material features, the readback in setup) is in the hyperframes skill's `references/path-tracing.md`; follow it as written.

## 18. Vendoring three

Vendor three as one pinned local file in the project, as the `path-traced-3d` example does, so a 2D project never loads it and a render never touches the network. Upstream built the FX bundle from three 0.186.1 with esbuild (format `iife`, minify, `legalComments: 'eof'`, target es2020) and a plugin that resolves only the bare `three` to `three/webgpu`. Addons import `three`, and an alias would also rewrite `three/tsl`. HyperFrames serves files, so an ES module bundle with the same resolution rule works too. Add an addon by importing it in the entry and exporting it on `FX`. After a rebuild, re-check every effect you rely on with a snapshot.

## 19. Verify

- Seek check: `npx hyperframes snapshot --at 4,0,4 --no-end`. The two stills at 4 s must be byte-identical. Upstream, shooting the same times in two different orders gave byte-identical PNGs for every class A recipe.
- Compare WebGL canvases from screenshots of their box. `toDataURL()` alone returns a blank buffer once the frame is composited.
- Snapshot the dive and the payoff, and each camera move and animation at a few times: check framing, lighting, that the object is where the narration says, and that DOM text does not collide with it.
- Without a hardware GPU, raise the readiness wait for heavy setups: `--timeout 170000` for `check` and `snapshot`, `--player-ready-timeout 180000` for `render`. A setup that times out can be reported as "Composition has zero duration".
- Render a short clip and look at the frames, not just the exit code.

## 20. Pitfalls that were actually hit

| symptom | cause | fix |
|---|---|---|
| WebGPU "initialised" but black, hashes identical | software WebGPU adapter lost its device | force the WebGL2 backend (`forceWebGL: true`); WebGPU is unverified |
| canvas text shows boxes for some syllables | glyph subsets not loaded | `await document.fonts.load(font, text)` before drawing |
| DOM background doesn't show through the FX canvas | post nodes write alpha 1 | opaque background, backdrop inside WebGL |
| compute particles one frame behind | WebGL2 transform-feedback ping-pong | run each compute twice per frame |
| transition never shows scene B | mixRatio 1 = A | tween 1 to 0 |
| grain or pulse moves while paused | TSL `time` | `uTime` |
| godrays fog the whole frame | no occluders, or shadows off | shadows on, light `castShadow`, objects between light and camera |
| GTAO "does nothing" | multiplied onto a dark scene | lit surfaces, or feed lighting through `TSL.builtinAOContext` |
| radialBlur white-out | default exposure 5 | `exposure: TSL.float(1)` |
| `const color = ...` TDZ error | shadowing a TSL import | keep TSL names and locals apart |
| the 3D line ran off both edges | world width = glyph px times PX | camera distance from the width (section 12) |
| hairline seams inside bevelled letters | overlapping contours in a variable font | merge contours, or no bevel (section 12) |
| setup never finishes in a render | awaited `requestAnimationFrame`, a timer or `scheduler.yield()` | await `renderer.compileAsync` and other library promises |
