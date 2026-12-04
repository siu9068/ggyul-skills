---
name: video-studio-isometric
description: >-
  Renders one video scene as a working isometric machine whose mechanism is the concept being explained (a cache key as a pin tumbler lock), timed to the narration and rendered frame by frame.
  Invents the object, builds it as a precise isometric SVG figure with the anatomy kit, scripts a fixed part and camera tour as a pure schedule on the scene's spoken words, and steps a virtual clock in headless Chrome to an mp4, or a VP9 webm with alpha.
  Use when a scene explains a mechanism through an invented machine metaphor: "캐시 키가 어떻게 동작하는지 기계로 보여줘", "이 개념을 아이소메트릭 일러스트 애니메이션으로", "해시 충돌을 장치처럼 그려서 움직여줘", "isometric explainer of how the rate limiter works", "isometric machine for scene 4".
  A whole video request goes through video-studio, which calls this per isometric scene. Not for formulas or graphs (manim), 3D scenes with real lighting (video-studio-3dscene or video-studio-blender), named looks and effects (video-studio-motion), or people, maps and charts (hyperframes).
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

# video-studio-isometric

One scene, one machine. The viewer understands the idea because they recognise a real object working:
a cache key becomes a pin tumbler lock, and when every pin lines up the plug turns. The machine is
an isometric SVG drawing built with the anatomy kit, its parts move on a fixed schedule set by the
words of the narration, and a headless Chrome renders it frame by frame on a virtual clock, so the
same scene always gives the same clip.

`<skill>` is this SKILL.md's directory. The kit (`kit/`) and the craft and API references are from
anatomy (MIT, `licenses/anatomy-LICENSE.txt`, commit in `UPSTREAM`). Everything runs locally: Node 22
or newer (built-in `WebSocket`), Chrome or Chromium (system Chrome, or Playwright's cached Chromium; set
`CHROME_PATH` for another), and `ffmpeg` with `ffprobe`. Nothing is downloaded or installed, so there is
no approval gate.

## When this engine fits

It fits a scene whose point is a mechanism: how X works, why Y skips work, what happens when Z
overflows. The test: can you name a physical object whose moving parts map one to one onto the idea,
and say in one sentence what moves and what that motion means? If yes, build it here.

It does not fit people, places, maps, charts, timelines, quotes, UI, or a list of features. Those
are `hyperframes` scenes (charts and maps included). Formulas, graphs and algorithm steps shown as
symbols are `manim`. A product or object that needs real light and perspective is `video-studio-blender`
or `video-studio-3dscene`. A named look on top of anything is `video-studio-motion`. When the request
fits none of the mechanism test, report `FAIL not a mechanism` and name the engine that fits.

Concepts mapped to objects in earlier figures (from upstream):

| Concept | Object |
|---|---|
| One shared GPU context serving many canvases | A gantry plotter: one print head visiting 16 wells |
| A cache key that skips work when nothing changed | A pin tumbler lock: when every pin matches, the plug turns and nothing is redrawn |
| Seven render targets with different bytes per texel | A chest of seven drawers, each as deep as its bytes |
| A separable blur (49 x 49 taps vs 49 + 49) | A bed-of-nails stamp beside two combs on rails |
| A spring that presses and leans | A test rig with springs, a probe and a dial gauge |
| A height profile | A profile (contour) gauge pressed against the edge |
| Light that depends on facing | A small photo studio: key and fill lamps around a turntable |

Two ways it fails: too abstract (stacked plates, labelled boxes) and too bland (one slab with a few
lines). The fix for both is a recognisable machine built from many small, precise parts.

## Size and time budget

Every scene is a Figure: one mechanism, 40 to 80 parts, SVG only, at most one WebGL layer. Never a
Hero or an Epic inside a video; if the idea needs more than one mechanism, ask the orchestrator to split
the scene. Budget per scene:

- Run `date` at the start. Within 20 minutes have stills rendering from a first build.
- Within 60 minutes have the final clip. Past 60 minutes, stop adding parts, render what exists if it
  passes step 7, and say what was left out. Past 90 minutes, report `FAIL over budget`.
- `parts` in the report counts the components a viewer could point at and name (a shuttle, a rail, a
  lamp), as you count them. `render_frames.mjs` prints `solids` (count of `.iso-solid`). Under 30 means the figure is too thin
  (the bundled template is 38); over 150 means it grew past a Figure.
- Rendering costs about 50 to 80 ms a frame at 1280x720 on an M-series Mac (measured on the template);
  a 10 s scene at 30 fps is well under a minute. Over 300 ms a frame, simplify the per-frame rebuilds.

## Inputs

From video-studio, per scene: the `storyboard.json` scene row (`id`, `duration`, `intent`, `beats`,
`inputs.concept`, `inputs.facts` as `research.json` fact ids or claim ids), the storyboard `fps` and the
`size` for the ratio being built, `brief.md` brand colours (background, accent) and fonts,
`narration/<lang>/timing.json` (and `words.json` when it was baked), optional `vo` offsets, and the
output path `clips/<id>-iso[-<ratio>][.<lang>].(mp4|webm)`. Work in `videos/<slug>/isometric/<id>/`.

Standalone (no video-studio project): the concept, length and ratio come from the request; default to
6 s, 16:9 at 1920x1080, 30 fps, and the upstream grey palette (leave `colors` out of `scene.json`), and
say so. Work in `videos/<slug>/isometric/<id>/` with a slug from the request. Without narration, cue times
are chosen by hand and written straight into `scene.json`, and the report says `cues: manual`.

## Steps

### 1. Truth

Collect the real numbers and behaviour of the thing explained: sizes, counts, thresholds, order of
events. Take them from `inputs.facts` (the `research.json` fact or `claims.json` claim each one comes
from). Every number the machine shows (ticks, an engraved count, how many pins) is one of those facts.
List them in `parts.md` with their fact ids.

### 2. Invent the object

Read `references/craft.md` section 1 (What "crafted" means) and section 2 under "Every figure" first.
Pick the machine, tool or instrument whose working is the concept. Write in `parts.md` one sentence:
what moves and what that motion means. Take only the finish of any reference, never its object. If no
object passes the mechanism test above, stop here with `FAIL not a mechanism`.

### 3. Parts list

In `parts.md`, 40 to 80 parts, grouped: base (plate, feet, groove, corner screws, label plate, ruler
strip), structure (posts, rails, frame bars, end stops), mechanism (carriage, bushings, springs,
plunger, needle), controls (knob, thumb screw) and the subject, which is the one lit part. Each part sits
on another part. `references/craft.md` section 3 has the vocabulary, one recipe per part; the contents
table at the top of the file lists them, so open only the recipes for parts on your list.

### 4. Cue times

Write `cues.spec.json`, one cue per moment the machine must react to a word:

```json
{"pins-set": ["b03", "핀이 모두 맞으면", -0.1], "turn": ["b04", "돌아갑니다", -0.1], "focus": ["b04", "그래서"]}
```

```bash
node <skill>/scripts/cues.mjs --video videos/<slug> --scene <id> --lang <lang> \
  --spec videos/<slug>/isometric/<id>/cues.spec.json --out videos/<slug>/isometric/<id>/cues.<lang>.json
```

Phrases match the way video-studio-motion's `when()` does (characters only, punctuation and spaces
ignored). Word times come from `words.json` when its `sig` matches `timing.json`, otherwise from an even
spread over the beat (`source: estimate`, a few hundred ms off; say so in the report). Beats start at
0.4 s into the scene and follow each other with no gap, unless the caller passes `--vo b03=0.4,b04=3.1`;
the HyperFrames scene must place `vo-<beat>` at the same offsets. With narration off, write cue times
by hand.

### 5. Build

```bash
W=videos/<slug>/isometric/<id>; cp <skill>/templates/scene.mjs $W/build.mjs
```

Write `$W/scene.json`: `id`, `duration`, `size` (the storyboard size for this ratio), `alpha`,
`colors` (`bg` and `accent` from brief.md), `font` (brand font family; a Hangul-capable one when any
engraved text is Korean), and `cues` copied from `cues.<lang>.json`. Then replace the template's machine
(everything between the two marked lines) with yours, and replace the template's default cue names on the
`CUES` line above them (`block2`, `block3`, `focus`) with your scene's own, or they stay in every scene.
Then build:

```bash
ISO_SKILL=<skill> node $W/build.mjs --config $W/scene.json    # writes $W/scene.html
```

Before writing geometry, read `references/craft.md` sections 4 (Tones), 5 (Painter's order) and 6
(Camera and composition), and `references/kit.md` sections 1 to 7 (the `iso-kit.mjs` API). The rest of
both files is lookup: each starts with a contents table, so open a section only when the scene needs
that part, primitive or material. The rules that carry over from upstream:

- Plan in world units with z up; plans are rounded rectangles `{x, y, w, d, r}`. Camera azimuth 45 by
  default (35 to 60 to show a long side), elevation 30. `fitProjection` fits it into the design box,
  which is 360 units tall whatever the output size; its `pad` sets the fill (aim for 55 to 65% of the
  frame). For 9:16 the box is tall: stand the machine up or turn its long side toward the viewer.
- Solids, not wireframes. Tone hierarchy: base `lo`, structure `mid`, subject `hi`, exactly one `lit`
  accent (the brand accent), the part the viewer should watch.
- Paint back to front with `depthOf`; split anything wrapping another part into back and front halves.
  Moving parts are built once at rest and moved with `translateAlong`.
- Every line ends on something. No leader lines, arrows or floating labels: words belong to HyperFrames
  captions and callouts, laid over the clip. At most one tiny engraved label on the machine.
- Round parts come from `kit/lathe.mjs`, pipes and cables from `kit/tube.mjs` (import them in the build
  the same way as `iso-kit.mjs`); their API is `references/kit.md` sections 10 and 11, their craft
  `references/craft.md` section 8. Upstream's `audit.mjs` is not shipped, so keep pipes few and check
  their crossings by eye on 4x stills.
- `references/kit.md` and `references/craft.md` mention upstream examples, the audit, React and the 3D
  mode; those files are not here.

### 6. Tour

Rewrite the `live` script's `draw(t)` for your machine, following `references/motion.md`: every value a
pure function of `t` through `spring`, `follow`, `held`, `pulse` and `integrate` from `kit/tour.mjs`
(their signatures and defaults are in that file's header), keyed on `CUES`. The whole kit is inlined into
the page, so those names and the kit's other exports already exist in `live`: do not declare a variable
called `rise`, `ring`, `pulse` or any other kit name. The camera is the `viewBox` (centre and zoom on critically damped springs). One primary
motion per beat, about 0.5 s of stillness after each change, settled for the last 0.3 s.

### 7. Stills and review

```bash
node <skill>/scripts/render_frames.mjs $W/scene.html --stills 0,<each cue + 0.4>,<duration - 0.05> \
  --out $W/stills --fps <fps> --size <w>x<h>
```

Read every PNG. Check: instantly a real object; dense with small parts at full size and still
rewarding cropped to 4x around the mechanism; the lit part is the one the narration names at that
moment; nothing passes through anything; lines end on edges; at zoom 1 (the wide view, before any
push-in) the machine fills 55 to 65% of the frame, and it stays inside the title-safe area wherever HyperFrames will put captions. Fix and rebuild.

### 8. Render

```bash
node <skill>/scripts/render_frames.mjs $W/scene.html --out videos/<slug>/clips/<id>-iso[-<ratio>][.<lang>].mp4 \
  --fps <fps> --size <w>x<h> --duration <scene duration>
```

`.mp4` is opaque h264, bt709. `.webm` is VP9 with alpha, the page background forced transparent; use it
when HyperFrames layers the machine over its own background. The script steps the virtual clock exactly
`1/fps` per frame (`requestAnimationFrame`, `performance.now`, `Date.now`, timers and CSS animations all
follow it; `Math.random` is seeded), screenshots each frame and pipes it to ffmpeg. It then opens a fresh
page, jumps straight to the check frame (the middle one unless `--check-frame N`), and compares hashes.
It prints one JSON line and exits non-zero unless `ok`:

```json
{"ok":true,"frames":60,"expected_frames":60,"duration":2,"fps":30,"size":[1280,720],"codec":"h264","alpha":false,"deterministic":true,"check_frame":30,"solids":38,"ms_per_frame":59,"problems":[]}
```

`ok` needs the ffprobe frame count equal to `round(duration * fps)`, the right size, alpha when `.webm`,
`deterministic` true, and no page exception or console error. `node <skill>/scripts/render_frames.mjs
--self-test` checks the renderer itself in a few seconds.

The clip has a language suffix whenever its cue times came from that language's narration; render one
clip per language and per ratio.

### 9. Report

```
video-studio-isometric: OK | FAIL <reason>
scene: <id>   object: <one sentence: what moves and what it means>   parts: <n> (solids <n>)
clip: clips/<id>-iso[-<ratio>][.<lang>].<ext>  <frames> frames  <duration> s  <codec>  alpha=<bool>
deterministic: true at frame <n>   cues: <source per beat>   build time: <minutes>
```

Then the manifest row for the orchestrator to write (workers never write `clips/manifest.json`):

```json
{"id": "s04", "engine": "isometric", "path": "clips/s04-iso.ko.mp4", "lang": "ko", "ratio": "16:9",
 "duration": 6.0, "fps": 30, "size": [1920, 1080], "alpha": false}
```

Numbers shown on the machine are claims like any on-screen text: list them with their fact or claim ids
so the orchestrator can check them, since `claims.py` cannot read pixels.

## Error recovery

| Symptom | Fix |
|---|---|
| `No Chrome found` | Set `CHROME_PATH` to Google Chrome or Chromium, or run `toolkit:video-studio-setup` for the web recording group (its Playwright Chromium is found automatically) |
| `deterministic: false` | `draw(t)` depends on earlier frames: a value integrated per frame, a `Math.random` call per frame, a stored event time. Rewrite it with `kit/tour.mjs` (`references/motion.md`) |
| `problems` lists an exception | Open `scene.html` in a browser, fix the script, rebuild |
| `screenshot is WxH, expected ...` | `--size` disagrees with `scene.json` `size`; rebuild with the storyboard size |
| Frame count off by one | `--duration` must be the scene `duration`; frames are `round(duration * fps)` |
| Lit part not in the brand accent | `scene.json` `colors.accent` missing, or a part forgot `lit: true` |
| Tofu boxes in engraved text | `font` lacks Hangul; use the brand Korean font or Pretendard / Noto Sans KR |
| `cues: "<phrase>" is not in beat` | The phrase must be spoken in that beat as written in `timing.json` text |
| Cue outside the scene | The scene's `duration` or `vo` offsets disagree with the narration; ask the orchestrator |

## References

| File | Read when |
|---|---|
| [references/craft.md](references/craft.md) | Step 2: sections 1 and 2 "Every figure". Step 5: sections 4, 5 and 6. Lookup through its contents table: part recipes (3), themes (7), round parts and pipes (8), exploded views (9), screens (10). Upstream text, contents table added |
| [references/kit.md](references/kit.md) | Step 5: sections 1 to 7, the `iso-kit.mjs` functions with signatures. Lookup: `lathe.mjs` (10), `tube.mjs` (11). Upstream text, contents table added |
| [references/motion.md](references/motion.md) | Writing `draw(t)`: the pure-time rule, keys from cues, springs, camera, pacing |

Optional and unverified: one WebGL shader layer, described in [references/webgl.md](references/webgl.md)
with `kit/gl.mjs` (`references/kit.md` section 13). No step uses it, and a WebGL layer has not been
tested under this renderer. Try it only when the subject is something lines cannot draw (fire, water,
lamp light), and check its determinism on a short clip before relying on it.
