# GSAP API under HyperFrames seeking

Ported from greensock/gsap-skills (MIT, commit aed9cfd, licence in `../licenses/gsap-skills-MIT.txt`):
`gsap-core`, `gsap-timeline`, `gsap-utils` and `gsap-plugins`, cut down to what a seeked video scene can use
and rewritten for HyperFrames. Everything here sits on the scene's one paused timeline `tl` from SKILL.md
step 6, with tweens at absolute seconds. HyperFrames seeks `tl` to any time in any order, so every value
must come from the tween's progress, a seeded function, or `t`.

## Banned in a scene

| API | Why | Instead |
|---|---|---|
| `gsap.from()`, `tl.from()` | Reads the element's current state as the end, which depends on what rendered before | `fromTo` with both ends written out |
| `repeat: -1` | Infinite length breaks the timeline duration and seeking | A finite `repeat: n` that ends inside the scene, or a periodic function of `t` in `renderAt` |
| `gsap.utils.random`, `"random(-100, 100)"` strings, `stagger: { from: "random" }`, `distribute({ from: "random" })`, `gsap.utils.shuffle` | `Math.random` underneath, new values every page load | `mulberry32(seed)` (in `type-and-fx.md`): draw once at build into an array, then index it |
| ScrambleTextPlugin | `Math.random` per update | Glyphs derived from progress with mulberry32 (`motion-design.md`, scramble) |
| `clearProps` | Strips inline styles at the end; seeking back does not restore them | Leave the end state; a later `fromTo` owns any change |
| `overwrite: "auto"` or `true` | Kills overlapping tweens when they first render, so the result depends on seek order | Default `overwrite: false`; do not overlap two tweens on one property |
| `gsap.matchMedia()`, `quickTo`, `quickSetter` loops, GSDevTools, ScrollTrigger, Draggable, Observer, Inertia | Live input, viewport or dev UI; nothing to seek | The ratio is fixed per composition; build each ratio's layout directly |
| `tl.play()`, `tweenFromTo`, `delay` chains | HyperFrames owns the playhead | Position parameter at absolute seconds |
| `onComplete` / `onStart` that change state | Not fired, or fired out of order, when seeking | Put the change in a tween or in `renderAt(tl.time())` |
| RoughEase with default `randomize: true`, CustomWiggle `type: "random"` | `Math.random` once at creation, so each page load gets another curve | See Easing below |

## Tweens

- `tl.fromTo(target, fromVars, toVars, position)` and `tl.set(target, vars, position)` are the whole
  vocabulary. `gsap.set` at build time is fine for the state before the first tween.
- `immediateRender`: `fromTo` applies its start state when created. When two `fromTo` tweens drive the same
  property of the same element, add `immediateRender: false` to the later ones, or the later start state
  overwrites the earlier tween before it plays. On an element that is visible before its first tween,
  `gsap.set(el, startState)` at build, then the tween (`review-and-sync.md` has the failure table).
- Use transform aliases, not the raw `transform` string: `x`, `y`, `z`, `xPercent`, `yPercent`, `scale`,
  `scaleX`, `scaleY`, `rotation`, `rotationX`, `rotationY`, `skewX`, `skewY`, `transformOrigin`. They
  apply in a fixed order (translate, scale, rotationX/Y, skew, rotation).
- `autoAlpha` instead of `opacity` for fades to and from 0 (sets `visibility: hidden` at 0).
- CSS variables tween directly: `{ "--hue": 180 }`. Good for driving a shader uniform or a gradient stop.
- Function values `x: (i, el, all) => i * 50` run once per target at first render; fine when the function
  is pure (index maths, a pre-drawn seeded array).
- Relative values (`"+=20"`, `"*=2"`) resolve against the value at first render. Only use them inside
  `fromTo` end values whose start is also written out, or skip them.
- `svgOrigin: "250 100"` (SVG only) rotates or scales several SVG elements around one point in the SVG's
  own coordinates. One element takes `svgOrigin` or `transformOrigin`, never both.
- Directional rotation suffixes: `rotation: "-170_short"` takes the shortest way round, `"_cw"` clockwise,
  `"_ccw"` counter-clockwise. Write them as absolute values in both ends of a `fromTo`
  (`{ rotation: 10 }, { rotation: "350_short" }`); a relative `"+=30_cw"` depends on the value before.

## Eases

Built-in names, each with `.in`, `.out` and `.inOut` (the bare name is `.out`):

| Family | Read |
|---|---|
| `none` | Linear. Camera drifts, progress values fed to `renderAt` |
| `power1` .. `power4` | Gentle to steep. `power2.out` and `power3.out` are the everyday arrival |
| `sine` | Softest; breathing, hovering |
| `expo`, `circ` | Very fast start, long settle; wipes and snaps |
| `back` | Overshoot: `back.out(1.7)` default, 1.2 subtle, 3 cartoonish |
| `elastic` | Spring: `elastic.out(1, 0.3)` (amplitude, period) |
| `bounce` | Hits the floor and bounces |

`gsap.defaults()` or `gsap.timeline({ defaults: { ease: "power2.out", duration: 0.5 } })` set shared
values. Any `p => value` function is also a valid ease, so a measured curve from `measured-motion.md` can
be passed as a function without loading CustomEase.

Plugin eases, all deterministic once built:

- `CustomEase.create("land", ".17,.67,.83,.67")` takes a CSS cubic-bezier, or normalized SVG path data
  for curves with several control points (`"M0,0 C0.05,0.44 0.17,0.44 ... 1,1"`).
- `CustomBounce.create("thud", { strength: 0.6, squash: 2, squashID: "thud-squash" })` gives a bounce
  and a matching squash ease to tween `scaleY` with the same timing.
- `CustomWiggle.create("shake", { wiggles: 8, type: "easeOut" })`. Types `easeOut`, `easeInOut`,
  `anticipate` and `uniform` are fixed curves. `type: "random"` calls `Math.random` at creation: do not use
  it. For an irregular shake, build a CustomEase path from mulberry32 points at build time.
- EasePack: `ExpoScaleEase.config(1, 4)` for zooms that should feel linear in perceived size;
  `SlowMo.config(0.7, 0.7)` for slow middle, fast ends; `RoughEase.config({ points: 20, strength: 1,
  randomize: false })`, always with `randomize: false` (the default is true and uses `Math.random`).

## Timeline position parameter

| Position | Meaning |
|---|---|
| `2.4` | Absolute seconds on `tl`; the default in this skill |
| `"+=0.5"`, `"-=0.2"` | After or before the end of the timeline so far |
| `"<"`, `">"` | Start or end of the previously added tween |
| `"<0.2"`, `">-0.1"` | Offset from the previous tween's start or end |
| `"word3"`, `"word3-=0.1"` | A label made with `tl.addLabel("word3", wordTime)` |

Absolute seconds keep accents on word times when tweens are edited later. Labels named after spoken
words, set from `timing.json` (`review-and-sync.md`), are the readable form of the same thing. Nested
timelines (`tl.add(child, 1.2)`) are fine when the child is also built paused and fully known at build.
Timeline `duration` is set by its children; a scene drawn only in `renderAt` needs `tl.set({}, {}, D)`.

## Utilities

Pure functions; all fine in `renderAt` and in function values. Omit the last argument to get a reusable
function.

| Call | Result |
|---|---|
| `mapRange(inMin, inMax, outMin, outMax, v)` | Linear remap; `mapRange(0, 1, 0, 360)(p)` |
| `normalize(min, max, v)` | To 0..1 |
| `clamp(min, max, v)` | Bound a value |
| `interpolate(a, b, p)` | Numbers, colours (`"#ff0000"` to `"#0000ff"`) and objects with matching keys |
| `snap(10, v)`, `snap([0, 100, 200], v)` | Nearest step or allowed value; pixel-snapping avoids shimmer on slow moves |
| `wrap(0, 360, v)`, `wrapYoyo(0, 100, v)` | Cyclic and ping-pong; the seek-safe way to loop: `wrap(0, 1, t / period)` |
| `splitColor("#6fb936")`, `splitColor(c, true)` | `[r, g, b]` 0..255 or `[h, s, l]`; brand colours into shader uniforms |
| `pipe(f1, f2, f3)` | Compose, e.g. `pipe(normalize(0, D), clamp(0, 1), snap(1 / 12))` for stepped animation on twos |
| `distribute({ base, amount, each, from, grid, axis, ease })` | Per-target values or delays by index or grid position |
| `toArray(sel, scope)`, `selector(scope)` | Real arrays of the scene's own elements |

`distribute` and object `stagger` take `from: "start" | "center" | "end" | "edges" | index | [0.25, 0.75]`
and `grid: [rows, cols]` (or `"auto"`, which measures layout: only after fonts are loaded). Never
`from: "random"`. For a random-looking order, shuffle an index array with mulberry32 once at build and use
`stagger: (i) => order[i] * 0.04` or `each` values read from that array.

## Plugins

Vendoring. GSAP 3.13 made every plugin free; their files sit in the npm `gsap` package under `dist/`.
The demos pin `gsap` 3.15.0 (`L/demos/package-lock.json`). A plugin must match the core version the page
runs: read the version in the GSAP script tag `hf init` wrote (the HyperFrames 0.9.26 templates load 3.14.2) and take
the plugin from that same version; when it differs from the 3.15.0 pin, say so in the report. Get the
file once and keep its licence header:

```bash
V=3.15.0   # or the core version from the composition's script tag
mkdir -p <hf project>/assets/lib && cd "$(mktemp -d)" && npm pack gsap@$V --silent && \
  tar xzf gsap-$V.tgz package/dist/SplitText.min.js && cp package/dist/SplitText.min.js <hf project>/assets/lib/
```

Load it after the GSAP tag with `<script src="assets/lib/SplitText.min.js"></script>` and call
`gsap.registerPlugin(SplitText)` before building the timeline.

| Plugin | `dist/` file | Seek check |
|---|---|---|
| SplitText | `SplitText.min.js` | Splits once at build; tweens on its units are ordinary |
| DrawSVGPlugin | `DrawSVGPlugin.min.js` | Ratio based |
| MorphSVGPlugin | `MorphSVGPlugin.min.js` | Ratio based |
| MotionPathPlugin | `MotionPathPlugin.min.js` | Ratio based; `align` measures layout at first render |
| Physics2DPlugin, PhysicsPropsPlugin | `Physics2DPlugin.min.js`, `PhysicsPropsPlugin.min.js` | Run SKILL.md step 8 seek check |
| CustomEase, CustomBounce, CustomWiggle | `CustomEase.min.js` (needed by both others), `CustomBounce.min.js`, `CustomWiggle.min.js` | Run step 8 if CustomWiggle is used at all |
| EasePack | `EasePack.min.js` | `RoughEase` only with `randomize: false` |

### SplitText

`SplitText.create(el, { type: "words,chars" })` returns `chars`, `words`, `lines` and `masks`. Await the
font first (`await document.fonts.load(...)`) and split once; never `autoSplit: true`, which re-splits
on font load or resize after the timeline exists. Options worth setting:

- `type`: split only what moves. Chars without words breaks lines mid-word unless `smartWrap: true`.
- `mask: "lines" | "words" | "chars"`: wraps each unit in an `overflow: clip` box for rise-from-under
  reveals; wrappers are in `.masks`.
- `linesClass: "line++"` numbers classes (`line1`, `line2`); `propIndex: true` writes `--char: 2` style
  index variables for CSS-driven offsets.
- `wordDelimiter` (string, RegExp, or `{ delimiter, replaceWith }`) and `prepareText(text, el)` for
  scripts without spaces; Hangul has spaces, so default words plus `word-break: keep-all` keeps lines whole.
- `ignore: "sup"` leaves children unsplit; `deepSlice` (default true) cuts nested `<strong>` per line.
- `aria: "auto"` adds a label and hides the pieces; harmless in a render.
- Add `font-kerning: none` on split text so the split does not shift letters; avoid `text-wrap: balance`.
  It does not split SVG `<text>`.

For plain lines, the grapheme split in `type-and-fx.md` needs no plugin; use SplitText for nested markup
or line masks.

```js
const s = SplitText.create(el, { type: "words,chars", mask: "words" });
tl.fromTo(s.chars, { yPercent: 110 }, { yPercent: 0, duration: 0.5, ease: "power3.out",
  stagger: { each: 0.03, from: "start" } }, 1.2);
```

### DrawSVG

`drawSVG` is the visible segment of the stroke, `"start end"` in % or length: `"0% 0%"` hidden,
`"0% 100%"` full, `"20% 80%"` middle only, `"100%"` equals `"0% 100%"`. Always `fromTo`:
`tl.fromTo(path, { drawSVG: "0% 0%" }, { drawSVG: "0% 100%", duration: 1 }, t0)`. A travelling dash is
`{ drawSVG: "0% 10%" }` to `{ drawSVG: "90% 100%" }`. The element needs `stroke` and `stroke-width`; fill
is untouched; contents of `<use>` cannot be drawn; single-segment paths draw most cleanly.
`DrawSVGPlugin.getLength(el)` gives the stroke length. The `pathLength` dash trick in `type-and-fx.md`
does the same without the plugin.

### MorphSVG

`morphSVG` takes a selector, element, path data, or `{ shape, ... }`. Shapes need not have equal point
counts. Run `MorphSVGPlugin.convertToPath("circle, rect, ellipse, line")` at build for primitives.

| Option | Use |
|---|---|
| `type: "rotational"` | Try when the default `"linear"` kinks mid-morph; `origin: "50% 50%"` (or two origins) sets its pivot |
| `map: "size" \| "position" \| "complexity"` | Segment matching when multi-segment shapes pair wrongly |
| `shapeIndex` | Which start point maps to the end's first point; fixes inside-out morphs. Find it while authoring with `"log"`, then write the number (or an array per segment) into the code |
| `smooth: 80 \| "auto" \| { points, redraw, persist }` | 3.14+: adds points for a smoother morph |
| `curveMode: true` | 3.14+: interpolates handle angles; fixes kinks on curves |
| `precision` | Decimals in output path data (default 2) |
| `precompile` | Precomputed strings for very heavy morphs; first-frame cost only |
| `render(rawPath, target)` + `updateTarget: false` | Draw the morph into a canvas inside the same tween |

### MotionPath

`motionPath: { path, align, alignOrigin: [0.5, 0.5], autoRotate, curviness, start, end }`. `path` is an
SVG path, selector, raw data, or an array of points (then `curviness` 0..2 smooths it). `autoRotate: true`
or an angle offset turns the element along the tangent. `start`/`end` (0..1) take part of the path. Use
`fromTo` with `motionPath: { ..., start: 0, end: 0 }` to `{ ..., end: 1 }`, or a plain `to` that is the
element's only tween on x and y. `align` reads layout at first render, so build after fonts and images
load. MotionPathHelper is an authoring editor; never in a scene.

### Physics2D and PhysicsProps

```js
tl.to(ball, { duration: 1.6, physics2D: { velocity: 900, angle: -60, gravity: 1400, friction: 0 } }, 2.0);
tl.to(chip, { duration: 1.2, physicsProps: { x: { velocity: 300, end: 520 }, y: { velocity: -200, acceleration: 900 } } }, 2.4);
```

Both are `to` tweens by nature: the start is the element's value when the tween first renders, so `set`
x and y right before them on the timeline (`tl.set(ball, { x: 0, y: 0 }, 1.99)`). With `friction: 0`
Physics2D is a closed form in time. With friction it steps at a fixed 30 steps per second and restarts
from step 0 when seeking back. A node check on 3.15.0 gave identical x and y for forward, backward and
direct seeks to the same time; still run the SKILL.md step 8 seek check (fwd and back to the same `m`) on
the scene, since the core version on the page may differ. Collisions are not modelled: a bounce or anything that hits
another body is a baked simulation (SKILL.md step 6).

## Licences

`../licenses/gsap-skills-MIT.txt` covers the text this file was ported from. The GSAP library files
copied into `assets/lib/` keep their own header (GSAP Standard License, free for this use since 3.13).
