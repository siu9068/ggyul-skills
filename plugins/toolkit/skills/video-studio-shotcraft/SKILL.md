---
name: video-studio-shotcraft
description: >-
  Gives every storyboard scene a shot from a 124-card shot library, shapes the whole video's energy arc, and lints the plan for slideshow monotony before anything renders.
  Shot cards (camera move, energy 1 to 5, shot size, hero moment, purpose, subject), an energy arc for
  the whole video, and free Freesound sound effects (CC0 or CC BY) with credits pinned to scene actions.
  Use at the storyboard stage or when a plan reads like slides: "스토리보드 장면마다 샷 붙여줘",
  "장면별 카메라랑 에너지 정해줘", "슬라이드쇼처럼 안 보이게 리듬 잡아줘", "무료 효과음 찾아서 붙여줘",
  "lint this storyboard for monotony before we render".
  A whole video request goes through video-studio, which calls this at stage 5. Not for building the
  effect itself (video-studio-motion), picking the concept or angle (video-studio-concept), or
  recording, narration and 3D renders (the other video-studio-* workers).
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

# video-studio-shotcraft

A storyboard that lists only engines and durations renders as a slideshow: every scene the same size, the
camera parked, the energy level from the first second to the last. This worker decides how each scene is
shot before anything renders, when a change costs one line of JSON instead of a re-render. It gives every
scene a shot from the card library, shapes the energy of the whole video, lints the plan, and plans the
sound effects.

`<skill>` is this SKILL.md's directory. Other paths are relative to `videos/<slug>/` in the user's project.

## Inputs

From video-studio stage 5: `storyboard.json` (scenes with `id`, `start`, `duration`, `engine`, `intent`,
`beats`, maybe `technique`, and `inputs.vo` on narrated scenes), `brief.md` (Mode, Purpose, Angle,
Structure, Taste dials `visual_variance`, `motion_intensity`, `information_density`, Signature device,
Narration, Music, plus Promise and Beat buys when the concept worker wrote them), and `narration/<lang>/timing.json` (plus `words.json` when it was baked) when
narration is on. Optional: the last three rows of `videos/ledger.md`, whose `shots` column lists the
cards each of those videos used at its hook, peak and close (step 3 reads it; a row without the column
constrains nothing). The caller also says whether the user already approved
network downloads for sound effects, and may ask for `shots` only (steps up to the lint; step 6 later) or
for `sfx` only (step 6 on an approved storyboard). video-studio asks `shots` first, then `sfx` once the
user approved the storyboard and the downloads together.

Standalone (the user hands over a storyboard and asks for shots or a lint): the same files; ask in one message
for any brief.md heading that is missing, or use the defaults (Taste 5/5/5, no signature device) and say so.

## The library

`<skill>/library/shots/<category>/<card>.md` holds 124 shot cards translated from video-shotcraft
(Apache-2.0, see `licenses/`). Each starts with frontmatter: `id`, `name`, `summary`, `use`, `duration`,
`energy` (1-5), `tags`. The body is the recipe: timing table, easing, staging, known pitfalls. The upstream
demo code the cards cite is not shipped; the card text is the spec for whoever builds the scene at stage 9
(hyperframes, with video-studio-motion when the scene has a `technique`).

`<skill>/library/index.json` lists every card's frontmatter plus `category`; `library/INDEX.md` is the same
as a table (id, name, energy, duration, use). Rebuild both whenever cards change:
`python3 <skill>/scripts/build_index.py` (it lists cards with a bad frontmatter and exits 1).

The cards were written for web product promos. Categories that fit any topic: `typography`, `transition`,
`rhythm`, `data`, `camera`, `effects`. Categories that assume a product UI on screen: `opening`,
`ui-entrance`, `interaction`. In topic mode, a card from those three works only after you swap the page for the
topic's own subject (a document, a map, a photo grid, a chart); read its `use` line first. `opening` is the
mildest of the three: only `crane-rise-reveal`, `spotlight-hero-card` and `text-as-mask` stage a product page,
the rest open on a wordmark, a title or an abstract field. Several cards inside
the any-topic categories also stage a page or a phone (camera `cursor-flyover`, `graze-face-tour`,
`steep-tilt-glide`, `terminal-3d`; effects `scanline-assemble-flyin`, `brand-frame-snap`,
`radial-ripple-phone-chips`), and `outro` is mixed: `ui-strip-away-outro` and `ui-to-brand-morph` need a UI,
the rest do not. The user can browse moving samples of every card at
https://vincentwei1021.github.io/video-shotcraft/library.html and name the ones they want.

## Steps

### 1. Index

Run `build_index.py` if `library/index.json` is missing or older than any card. Read `library/INDEX.md`
once per session.

### 2. Lay the energy arc

Read [references/energy-arc.md](references/energy-arc.md). Assign each scene a segment (open, hero, climb,
close) following brief.md `Structure`, and a target energy 1-5. Set the peak and the static-camera limit from
`motion_intensity`, variety from `visual_variance`, holds and text scenes from `information_density`.
Choose the one hero scene. Decide which scenes carry the Signature device (two at most).

When brief.md has `Beat buys` (one line per beat: id, role, importance 1-3), a scene's energy follows the
highest importance among its `beats`: 3 is the peak or the hero, 2 sits between, 1 is a breathing scene.
The hero is the scene carrying the importance-3 beat the `Promise` names. Without Beat buys, set energy
and the hero from the segments alone.

### 3. Pick a card per scene

Filter `library/index.json` by target energy and by category (step 2's segment, the scene's engine, the
mode rule above). Read the two or three candidates' full card files, then choose one. Rules from
[references/shot-rules.md](references/shot-rules.md) that decide most choices: one protagonist in the open
(Q5), one technique stars once per video (P4), information-dense scenes face the camera (Q6), no handheld
shake on bright UI (Q3), at most two text-only scenes in a row.

With ledger rows from the caller, avoid a card one of those videos used for the same role (hook, peak,
close) unless no other card fits: the same peak card three videos running made them look alike.

The engine stays the orchestrator's choice. A card is motion grammar: a `recording` scene takes a camera or
interaction card for its auto-zoom and overlays; a `blender` scene takes a camera card for its move;
`hyperframes` scenes take any card. A card that only works on another engine goes in the report as a
suggestion, not into the storyboard.

### 4. Write the shots

Add `shot` to every scene:

```json
"shot": {"card": "data/chart-live-moves", "energy": 4, "shot_size": "medium", "camera": "push",
         "hero": false, "purpose": "The growth curve is the one number the viewer must remember.",
         "subject": "the growth curve", "signature": true}
```

`card` is the card's `id`. `purpose` is one sentence on what this scene gives that no other does; `subject`
is the one thing the eye lands on. `signature` is optional and only on scenes carrying the Signature device.
Leave every other scene field as it is: durations, engines and segments are the approved timing.

### 5. Lint until it passes

```bash
python3 <skill>/scripts/storyboard_lint.py storyboard.json [--max-static <0.4-0.75 from motion_intensity>]
```

It prints `{"verdict": "pass|revise|fail", "issues": [...], "notes": [...]}` (each entry `{"scene", "rule",
"fix"}`) and exits 0 only on pass. `issues` decide the verdict: `shot-missing`, `shot-invalid` (fail);
`purpose-missing`, `subject-missing`, `same-subject` (neighbours), `signature-overuse` (more than two). Apply
each `fix` by changing the shot (card, size, camera, energy, subject), never the approved durations or engines,
and run it again. Stop after 3 rounds. An issue that needs a storyboard change (merge two scenes, swap an
engine) goes to the report for the orchestrator to show the user.

`notes` never fail the lint: `size-run` (the same shot size three in a row), `static-share`, `no-hero`,
`text-run` (three text-only HyperFrames scenes in a row), `energy-flat`, `energy-end` (peak not in the last
40% of the runtime), `energy-plateau`. They count labels this skill wrote itself, and a plan changed only to satisfy
them (a camera move or a new shot size on every scene) gave a film where each scene looked different and
the whole looked careless. Read each note as a question: change the shot when the scene would be better for
it, leave it when the structure asks for the repetition (a held shot, a typographic essay, one layout kept
on purpose). Monotony is judged on the rendered frames by `video-studio-judge`, not here.

### 6. Plan the sound effects

Read [references/sfx.md](references/sfx.md). Write each cue as a need (scene, action, material, length,
licence) and take what the `hyperframes:media-use` bundle covers first, copying those files into `sfx/`.

Before the first Freesound call, unless the caller passed that the user already approved downloads, show
the user the list of queries and the licence policy (CC0, or CC BY with credit) and wait for a yes:

```
Freesound: <n> searches (<queries>), then download the chosen MP3 previews into sfx/ with credits in
sfx/credits.json. Licence: CC0 only | CC0 + CC BY (credit in the video description). Go ahead?
```

No yes: skip Freesound, use the bundle, and say so in the report. With a yes: `search`, choose by source
match first, `get` the chosen ids, then `analyze` any bundled file whose peak is not at its start. Add each
scene's cues as `"sfx": [{"t": <seconds from scene start, minus the file's energy_peak_seconds>, "file":
"sfx/<name>.mp3"}]`.

Action times on a narrated scene come from the narration. The scene's `inputs.vo` maps each beat id to
that beat's start in seconds inside the scene (`{"b03": 0.4, "b04": 4.62}`); it is the field to read,
under `inputs`, not at the scene's top level. An action the narration names lands at `inputs.vo[<beat>]`
plus the word's start from `narration/<lang>/words.json` (when its `sig` matches `timing.json`), or plus
an even spread of the beat's `duration` over its characters without words.json. Only when a narrated
scene has no `inputs.vo` assume the first beat at 0.4 s and the next ones back to back by `timing.json`
`duration`, and name those scenes in the report. Cue placement is in references/sfx.md.

### 7. Report

```
video-studio-shotcraft: OK | REVISE | FAIL <reason>
lint: pass after <n> rounds | revise: <rule> at <scene>, ... | fail: <rule> at <scene>   notes left: <rule> at <scene>, ... | none
arc: <scene>:<energy> ... (peak <scene>, hero <scene>, signature <scenes or none>)
shots: <scene> <card> <size>/<camera> ...
sfx: <n> cues (<b> bundled, <f> Freesound, CC BY: <ids or none>), timed from <inputs.vo + words | inputs.vo + even spread | assumed 0.4 s at <scenes>> | skipped: <reason>
not auditioned: <files or none>
needs the user: <storyboard changes the lint asked for, cards that need another engine, or none>
```

`OK` means the lint passed and every scene has a shot. `REVISE` means issues remain after 3 rounds; list
them. `FAIL` means storyboard.json could not be read or written.

## Scripts

| Script | Does | Self-test |
|---|---|---|
| `scripts/build_index.py` | Card frontmatter to `library/index.json` and `library/INDEX.md` | `--self-test` |
| `scripts/storyboard_lint.py` | Slideshow-monotony lint on the shot plan | `--self-test` |
| `scripts/sfx_source.py` | Freesound search, licence-checked download, credits, audio measurement | `--self-test` (offline) |

## References

| File | Read when |
|---|---|
| [references/energy-arc.md](references/energy-arc.md) | Step 2: segments, energy scale, taste dials |
| [references/shot-rules.md](references/shot-rules.md) | Steps 3 and 4: shot fields, rhythm and camera rules |
| [references/sfx.md](references/sfx.md) | Step 6: sources, query writing, licences, cue placement |
