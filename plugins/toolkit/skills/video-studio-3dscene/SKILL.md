---
name: video-studio-3dscene
description: >-
  Builds subject-explainer 3D scenes in three.js as seekable HyperFrames sub-compositions: an orrery, binary heap operations, light refraction, a unit cell, a city diorama.
  Picks a topic recipe (224) and a named look (style, lighting, composition, motion and material profiles) from a lexical catalogue, builds with seeded procedural kits (buildings, nature, props, creatures, primitives) and lighting rigs, and draws every frame as a pure function of t.
  Storyboard engine `three`: writes the scene's sub-composition at composite, or a standalone clip when asked.
  Use for a 3D model of the real subject, its space, motion or arrangement: "태양계 궤도를 3D로 보여줘", "힙 삽입 과정을 3D 장면으로", "빛의 굴절을 3D로 설명하는 장면", "미니어처 도시 디오라마 장면", "make scene 4 a 3D orrery".
  A whole video request goes through video-studio. A named visual effect or shader look is video-studio-motion; product or device mockups and 3D titles are video-studio-blender; isometric machine illustrations are video-studio-isometric; equations and formula morphs are manim.
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

# video-studio-3dscene

A 3D scene here explains one subject: planets on Kepler orbits, a heap re-ordering itself, a ray
bending at a surface, atoms in a unit cell, a toy city. It is built in three.js inside a HyperFrames
sub-composition and drawn as `renderAt(t)`, so HyperFrames can seek any frame in any order and get the
same picture. A catalogue suggests what to show and how it should look; seeded kits and lighting rigs
supply the parts; the frame contract comes from video-studio-motion.

`<skill>` is this SKILL.md's directory. Scripts are Python 3 stdlib only and run from any directory.
The vendored source is viettranx/3dviz-pro-max (MIT, `<skill>/licenses/3dviz-pro-max-LICENSE.txt`,
commit in `<skill>/UPSTREAM`). Define `hf` as video-studio-motion does:

```bash
PLUGIN_ROOT=$(ls -d ~/.claude/plugins/cache/hyperframes/hyperframes/*/ | sort -V | tail -1)
hf() { HYPERFRAMES_SKIP_SKILLS=1 HYPERFRAMES_NO_UPDATE_CHECK=1 npx --yes "hyperframes@$(basename "$PLUGIN_ROOT")" "$@"; }   # not plugin-cli.mjs: since 0.9.33 it runs the CLI from another folder and the project is not found
```

## The rules that come first

Every frame is a pure function of `t`. No `Math.random`, `Date.now`, `performance.now`, rAF loops,
`THREE.Clock`, `mixer.update(delta)` or per-frame physics steps. Simulations and algorithm runs are baked
once at load, then read at `t`. The full contract (renderer setup, `buildReady`, the time-driven render,
the seek check) is in
[video-studio-motion/references/shader-and-3d.md](../video-studio-motion/references/shader-and-3d.md)
sections 2, 9, 10 and 19, and step 6 of [video-studio-motion/SKILL.md](../video-studio-motion/SKILL.md).
Follow it as written; this skill does not restate it. [references/seekable.md](references/seekable.md)
lists what was changed in the vendored kits, rigs and models to meet it, and how to convert more.

Recipes and profiles are design guides, not verified science. More than half of the 224 recipes say
in `known_limits` that no scene runtime, rendering or numerical calibration was run for them. Every fact
the scene shows on screen (a number, a label, a named law, a ratio, a direction of flow) needs a claim
in `claims.json` with a real source: a file in the project, or `"source": "url:<https url>"` from
`research.json` in a topic video. A recipe's own `claims` and `sources.json` entries point you at
where to look; they are not the source of the claim.

## Inputs

From video-studio, per `three` scene: the storyboard scene (`id`, `duration`, `intent`, `beats`,
`inputs`, `shot`), the storyboard `fps` and `size`, the ratio being built, `brief.md` (Brand colours
and fonts, Taste, Signature device), `claims.json`, `research.json` in a topic video,
`narration/<lang>/timing.json` when narration is on, and either the HyperFrames project dir (`hf/`,
`hf-9x16/`, ...) at stage 9, or `--clip <path>` when the orchestrator wants a rendered clip instead.
The user's approval for downloads may come with the call.

Standalone (the user asks for one 3D scene without a video): subject, length and ratio come from the
request. Ask once for what is missing, or use 8 s, 16:9, 30 fps and say so. Make a project with
`hf init <dir> --non-interactive --skip-skills --resolution <landscape|portrait|square>` and build the
scene as its only sub-composition.

## Steps

### 1. Name what the scene explains

One line in the scene's own subject: what the viewer must understand by the last frame, and which state
changes over the scene ("the heap's array and tree stay in step while 3 sifts up two levels"). Then the
state that changes, its start and end values, and the moment the narration names each change.

### 2. Find a topic recipe

```bash
python3 <skill>/scripts/search.py "binary heap" --collection recipes
python3 <skill>/scripts/resolve.py recipe.binary-heap-operations
```

Search is lexical (weighted BM25). Use the mechanism's own words: "planet orbit kepler" finds
`recipe.kepler-equal-area-orbit` first. A phrase that only names the subject reaches a recipe through
`search.query_aliases` in `data/manifest.json` ("solar system", "블랙홀"); add an alias there when a
plain name misses. Black holes and gravitational lensing: `recipe.black-hole-point-mass-lensing`, with
the reusable sky pass `templates/rigs/lens-pointmass.js`. Read the resolved record's
`objective`, `state_contract`, `invariants`, `motion_guidance`, `object_craft` and `known_limits`; take
what fits the line from step 1. A missing recipe is a coverage gap, not a limit: build from step 1.

### 3. Pick a named look

```bash
python3 <skill>/scripts/search.py "toy miniature city" --kind style-profile
python3 <skill>/scripts/search.py "warm dusk" --kind lighting-profile
python3 <skill>/scripts/design-context.py "binary heap operations explainer"
```

`design-context.py` returns the top recipes plus two candidates per vendored kind (style, lighting,
composition, motion, material) with their records resolved. A style profile's `defaults.values` holds
the palette roles, value structure, sky, fog, lights, camera and post numbers. Keep its structure;
replace palette hexes with brief.md brand colours by role (dominant, shadow, hero accent). Taste moves
it: `visual_variance` high allows a bolder style, `information_density` sets how many labels the scene
carries, `motion_intensity` sets how far and fast the camera moves.

Record the choice in the scene's storyboard row, next to the existing fields:
`"three": {"recipe": "recipe.<id>", "look": "knowledge.<id>", "lighting": "knowledge.<id>", "how": "<one sentence>"}`.
Standalone, write it to `<proj>/3DSCENE.md` with the report.

### 4. Ground the facts

List every on-screen fact, find it in `claims.json`, and add what is missing with its source before
building. Display scales that are not real (enlarged planets, compressed distances) get a caption that
says so, as the recipe's `known_limits` usually asks. Read
[references/object-reasoning.md](references/object-reasoning.md) for the important objects and
[references/subject-clarity-and-motion.md](references/subject-clarity-and-motion.md) when the
explanation still feels generic.

### 5. Put three, kits and rigs in the project

Pin three to 0.186.1, the version video-studio-motion's demos pin. Once per HyperFrames project, if
`<hf>/assets/lib/three/build/three.module.js` is missing: this is a network download, so show the
command and wait for yes unless the caller says the user approved it.

```bash
T=$(mktemp -d) && (cd $T && npm pack three@0.186.1 >/dev/null && tar xzf three-0.186.1.tgz)
mkdir -p <hf>/assets/lib/three/examples <hf>/assets/3d <hf>/licenses
cp -R $T/package/build $T/package/LICENSE <hf>/assets/lib/three/
cp -R $T/package/examples/jsm <hf>/assets/lib/three/examples/     # addons, only if a rig needs them
cp -R <skill>/templates/{kits,rigs,models} <hf>/assets/3d/
cp <skill>/licenses/3dviz-pro-max-LICENSE.txt <hf>/licenses/
```

`templates/rigs/`: `lighting-sun.js` (key, hemisphere fill, rim; dusk golden hour by default, overcast
in its comments), `lighting-night-lantern.js` (moon and capped practicals), `lighting-studio.js`
(`RoomEnvironment` plus three `RectAreaLight` panels and a contact shadow), `post-stack.js` (bloom,
vignette, depth of field, tone mapping; needs pmndrs `postprocessing` vendored the same way, a second
download), `lens-pointmass.js` (a full-screen star sky bent by the point-mass lens equation, with an
optional black-hole shadow and ring; usage at its top). `templates/kits/README.md` lists the kits and their `renderAt` calls. `templates/models/`
holds pure maths: Kepler orbits, prism refraction, Bessel membrane modes, loop magnetic field, Fourier
series, SVD, covariance and seeded Gaussian samples, and the baked double pendulum. Read
[references/lighting-direction-and-scale.md](references/lighting-direction-and-scale.md) before
changing a rig's direction or scale, and [references/object-craft.md](references/object-craft.md) when
a kit's shape or material is not good enough at the shot's distance.

### 6. Build the sub-composition

Write `compositions/<scene id>.html` with its own import map and one module script. A working
skeleton is `tests/seek-smoke/mounted/s01.html`; this is its shape:

```html
<script type="importmap">
  { "imports": { "three": "./assets/lib/three/build/three.module.js",
                 "three/addons/": "./assets/lib/three/examples/jsm/" } }
</script>
<script type="module">
  import * as THREE from "three";
  import { createSunRig } from "./assets/3d/rigs/lighting-sun.js";
  // renderer, scene, camera sized to the storyboard size; rig and kits built once
  function renderAt(t) { /* poses, camera, labels from t only */ renderer.render(scene, camera); }
  window.__hf = window.__hf || {};
  window.__hf.buildReady = window.__hf.buildReady || {};
  window.__hf.buildReady["<scene id>"] = (async () => {
    /* bake simulations and algorithm steps; await document.fonts.load(...) */
    await renderer.compileAsync(scene, camera);
    const tl = gsap.timeline({ paused: true });
    tl.set({}, {}, <scene duration>);
    tl.eventCallback("onUpdate", () => renderAt(tl.time()));
    window.__timelines = window.__timelines || {};
    window.__timelines["<scene id>"] = tl;
    renderAt(0);
  })();
</script>
```

- Register the timeline with the literal `window.__timelines["<id>"] = tl`; HyperFrames' static guard
  does not see the one-line `(window.__timelines = ...)[id]` form.
- Camera from `shot`: `shot_size` sets the framing distance, `camera` the move (push, pull, orbit,
  track as tweens on a private pose timeline; handheld as a sum of sines of `t`, never noise from a
  live RNG). One move per scene; a dive into the hero object beats an orbit. `shot.subject` is the
  object that must be readable at the scene's peak.
- Labels, numbers and copy stay DOM above the canvas, positioned by projecting a 3D point in
  `renderAt` (shader-and-3d.md section 10). Korean copy needs a Hangul font from brief.md, loaded with
  `document.fonts.load` in setup. Copy that changes per language is a composition variable
  (`data-var-text`).
- An algorithm walkthrough is a precomputed list of states with start times; `renderAt` eases between
  the current step and the next. Never run the algorithm inside `renderAt`.
- Size the WebGL buffer once to the composition's pixel size. For a layered clip use
  `new THREE.WebGLRenderer({ alpha: true })` and no `scene.background`.

### 7. Sync to the words

State changes land on the narration word that names them, or about 0.1 s before. A word's time on the
scene timeline is `inputs.vo[<beat>]` plus the word's start inside that beat's wav. Get the word starts
in this order, before any time goes into `renderAt`:

1. `narration/<lang>/words.json` exists and each beat's `sig` matches `timing.json`: use it.
2. Narration wavs exist (`narration/<lang>/<beat>.wav`, copied to `hf/assets/narration/<lang>/`): bake
   `words.json` with `hf transcribe <wav> --json --model small --language <code>` per beat (`small.en`
   for English; the default `small.en` translates other languages into English). Every run overwrites
   `assets/transcript.json`, so copy it before the next beat. Clean and align the words to the beat
   text as
   [video-studio-motion/references/review-and-sync.md](../video-studio-motion/references/review-and-sync.md)
   section 1 says, and write `"source": "transcribe"`.
3. Only without wavs, or when the transcript fails that section's quality check: the loudness envelope
   from the same section, then the even-spread estimate. Syllable or character counts are the estimate;
   name the beats that use it in the report.

A generator that writes scene data from the storyboard (a `gen.mjs` writing a `story.js`) reads
`narration/<lang>/words.json`, shaped
`{"source": "transcribe", "beats": {"b03": {"sig": "<sig>", "words": [["웹은", 0.08, 0.36], ...]}}}`
with times in seconds from each wav's start, and inlines the scene's beats: compositions may not fetch.
The `when(beat, phrase)` helper in that section looks a phrase up in those words.

### 8. Check

1. `hf check --json` on the project: no errors.
2. Seek determinism, as video-studio-motion step 8 runs it, on the renderer the final render uses.
   `hf render` auto-probes the GPU and prints which it got ("hardware gpu" or SwiftShader); a check on
   SwiftShader says nothing about a hardware-GPU render. Pick one and pass the same flag to the check
   and to every render of this scene: `--no-browser-gpu` forces SwiftShader (byte-stable; prefer
   it), `--browser-gpu` forces the hardware GPU. Pick `m` in the busiest moment and `a < m < b`,
   snapshot `--at <a>,<m>` and `--at <b>,<m>` with `--no-end --keep` and that flag, and `cmp` the two
   stills at `m`. Also confirm the stills at `a` and `m` differ, so a blank canvas cannot pass. A
   difference means `renderAt` reads something not derived from `t`. The composite render belongs to
   video-studio: the report line names the renderer so it renders with the same flag.
3. `hf snapshot <proj> --composition <scene id> --review` and look at the frames with
   [references/visual-anti-slop.md](references/visual-anti-slop.md): subject readable at phone width,
   labels inside the title-safe box and not colliding with geometry, light direction consistent,
   every on-screen fact matching its claim.
4. Frame cost: `hf render <proj> --quality draft --workers 1 <renderer flag> -o <tmp>.mp4`, capture time over frame
   count. Over about 1 s a frame, lower shadow map size, T2 texture size, or instance counts.

### 9. Standalone clip

Only when the orchestrator passes `--clip` (or the user asks for a file): build the scene as the only
sub-composition of a project at `videos/<slug>/three/<id>/` (one per ratio), at the storyboard fps and
size, then

```bash
hf render videos/<slug>/three/<id> --fps <storyboard fps> --no-browser-gpu -o clips/<id>-3d[-<ratio>][.<lang>].mp4
hf render videos/<slug>/three/<id> --fps <storyboard fps> --no-browser-gpu --format webm -o clips/<id>-3d[-<ratio>][.<lang>].webm   # alpha
```

Use `--browser-gpu` instead when step 8 checked on the hardware GPU. Check the duration with `ffprobe`
(within one frame of the scene). Do not write `clips/manifest.json`;
report the row and video-studio adds it.

## Report

```
video-studio-3dscene: OK | FAIL <reason>
scene: <id>   recipe: <id|none>   look: <id>   lighting: <id>   how: <one sentence>
files: compositions/<id>.html assets/3d/ [assets/lib/three/] [licenses/3dviz-pro-max-LICENSE.txt]
clip: <path> <duration> s <codec> alpha=<bool>          (only with --clip)
claims: <ids shown on screen>   words: transcribe | envelope | estimate (<beats>)
determinism: SAME at <m> s on <swiftshader|hardware gpu> (render with <--no-browser-gpu|--browser-gpu>)   frame: <seconds> s at <w>x<h>
```

## References

| File | Read when |
|---|---|
| [references/seekable.md](references/seekable.md) | Converting an upstream scene or a recipe's motion to `renderAt(t)`; what changed in the vendored code; the smoke test |
| [references/object-reasoning.md](references/object-reasoning.md) | Deciding what makes the important objects recognisable before building |
| [references/object-craft.md](references/object-craft.md) | A kit or custom object looks generic at the shot's distance; material direction |
| [references/subject-clarity-and-motion.md](references/subject-clarity-and-motion.md) | The explanation reads as decoration; what changes and what stays fixed |
| [references/lighting-direction-and-scale.md](references/lighting-direction-and-scale.md) | Changing a rig's direction, scale or day and night state |
| [references/visual-anti-slop.md](references/visual-anti-slop.md) | Reviewing snapshots |
| [templates/kits/README.md](templates/kits/README.md) | Using a kit: contract, `renderAt` per module, seeds, T2 surfaces |
| [video-studio-motion/references/shader-and-3d.md](../video-studio-motion/references/shader-and-3d.md) | The frame contract, renderer setup, camera from time, post effects allowed under seek |

Self-tests: `python3 <skill>/tests/test_catalog.py`, `node <skill>/tests/bake.test.mjs`, and
`bash <skill>/tests/seek-smoke/run.sh <unpacked three@0.186.1 dir>` (needs the HyperFrames plugin).
