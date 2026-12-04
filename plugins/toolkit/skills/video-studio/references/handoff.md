# Project layout and stage contracts

Everything for one video lives under `videos/<slug>/` in the project. `<slug>` is short kebab-case
(`launch-2026-11`, `signup-demo`). Each stage reads only files listed here, so a stage can be re-run
alone and a later session can resume from what is on disk. `<lang>` directories exist even for a
single-language video, so paths never change shape when a language is added.

```
videos/<slug>/
  brief.md                          stage 1
  sfx/, sfx/credits.json            stage 5, sourced sound effects (video-studio-shotcraft)
  research.json, concepts.md        stage 1, topic videos (video-studio-concept)
  reference/                        stage 1, only when the user gave a reference film or images (reference.md)
  script.md, script.<lang>.md       stage 3 (other languages: localize.md)
  claims.json                       stage 3, checked again at stage 9
  narration/<lang>/beats.json       stage 4 input   (narration on)
  narration/<lang>/<id>.wav, timing.json            stage 4 output
  storyboard.json                   stage 5, beat-snapped at stage 6
  hf/assets/bgm/ (full.wav, audio.json, bed-raw.wav, grid.json, track.wav, credits.json)   stage 6 (music on)
  recordings/<lang>/<flow>.flow.json, <flow>.mp4, <flow>.json, <flow>.taps.json    stage 7
  clips/<id>-<name>[-<ratio>][.<lang>].(mp4|webm), *.camera.json, manifest.json    stage 8
  remotion/, manim/                 stage 8, only when a scene uses them
  isometric/<id>/, stock/<id>/, stock/credits.json, CREDITS.md   stage 8, only when a scene uses them
  hf/, hf-9x16/, hf-1x1/            stage 9, one HyperFrames project per ratio (formats.md)
  hf*/variables/<lang>.json         stage 9, before the first hf check: {"lang": "<lang>"} plus every language-dependent value
  hf*/variables/hook-<k>.<lang>.json, ch-<channel>.<lang>.json   stage 10 overlays (deliver.md)
  hf/grade.json                     stage 9, the one grade payload (polish.md)
  appstore.json, hf-appstore/       stage 10, App Store preview (appstore.md)
  review/gates.json, review/lint.json, review/look/, review/frames/, review/<id>-r<N>.json, review/film-r<N>.json, review/film/, review/verdict.md   stage 10 (video-studio-judge)
  out/<slug>-<lang>[-<ratio>][-<variant>].mp4, .thumb.jpg, .poster.jpg, .srt   stage 10
```

`videos/*/recordings/**/.auth.json` must not be committed. Whether the rest is committed is the user's
call; rendered media is large (`recordings/`, `clips/`, `remotion/node_modules`, `narration/**/*.wav`,
`out/`). If the project has a root `.gitignore` you may edit, add those lines; otherwise list them in the
final report for the user to add.

Paths inside `storyboard.json` and `claims.json` are relative to `videos/<slug>/`, except a claim's
`source`, which is relative to the project root (or a `url:` source in a topic video).

## brief.md

Plain markdown with these headings, every one filled (a default is fine if it is marked `(default)`):
Mode (promo or release), Purpose, Audience, Length (seconds), Formats (primary first: 16:9, 9:16, 1:1),
Languages (primary first), Tone, Narration (on/off), Music (on/off, optional `library <folder>` of licensed tracks, and at stage 6 its source: library, audio-library, ytdlp or generated), Recording
(which flows, or none), Brand (colours, fonts, logo path, or "from project"), Call to action,
Deliverables (any of: App Store preview, hook variants, channel end cards with the channel list and
links, thumbnails, SRT, loop cut; or none), Reference (the films or images the user gave as a model for
the look or pacing, or none; `reference.md`).

Two more headings on every brief: Subject (`project`, a video about the user's repo or product, or
`topic`, any other subject) and Promise (what kind of video this is and stays: motion-led, footage-led,
explainer with diagrams; later stages may not fall back to stills or cards to save time).
A `topic` brief also carries what `video-studio-concept` writes: Angle, Structure, Taste
(`visual_variance`, `motion_intensity`, `information_density`, each 1 to 10 with a reason) and Signature
device (one visual idea, used in at most two scenes). It also writes Beat buys: one line per planned beat,
`- b01 hook, 3: this beat buys: ...`, ending in the fact ids a factual beat states; the script stage writes
each beat to deliver its line. A `project` brief fills Angle and Taste too, from
the same worker when the user wants a less standard promo, else `(default)`. Recording is `none` for most
topic videos.

## research.json, concepts.md (topic videos)

```json
{"topic": "토성의 고리", "facts": [{"id": "f01", "text": "...", "quote": "<verbatim sentence from the page>", "url": "https://...", "date": "2025-03-01",
  "credibility": "high"}], "angles": [{"id": "a1", "pitch": "...", "grounded_in": ["f01"]}]}
```

A fact may carry `kind` (`landscape`, `news`, `data`, `audience`, `expert`). `concepts.md` holds three concepts that differ in kind; the chosen one is copied into `brief.md`. Facts
that reach the screen become claims with `"source": "url:<url>"` and a substring of the fact's `quote` as `evidence`. Their
ids are `c` plus the fact id (`cf03`); the script stage keeps them when it rewrites `claims.json`.

## claims.json

```json
{"claims": [{"id": "c01", "text": {"ko": "2명부터 20명까지", "en": "2 to 20 players"},
             "source": "apps/ios/Core/Models/Values.swift", "evidence": "public static let maxPlayers = 20",
             "note": "minPlayers = 2 sits two lines above"}],
 "allow": ["9:41"]}
```

One claim per factual statement the video makes: counts, limits, speeds, prices, platform support,
"no sign-up", feature names. `evidence` is a literal string in `source` (whitespace-insensitive), or a
phrase from a commit when `source` is `git:<rev>`. `text` holds the on-screen wording per language; with burned-in captions a twin claim `<id>-vo` holds the spoken wording.
For `url:` sources, `claims.py` checks offline that `research.json` has a fact with that url whose `quote`
(copied verbatim from the page) contains `evidence`; it does not fetch the page. `allow` lists numbers that are not claims (a mocked clock, a version string already claimed elsewhere).
`<skill>/scripts/claims.py` checks sources and scans the HyperFrames text for any number without a
claim. It cannot read pixels: text inside Remotion or Blender clips is claimed by hand the same way.

## narration/<lang>/beats.json

```json
{"beats": [{"id": "b01", "text": "spoken words only"}]}
```

One beat per row of that language's script narration column, in order. ids are stable across
languages and edits, so only a changed line is re-synthesized.

## storyboard.json

```json
{
  "slug": "signup-demo", "fps": 30, "size": [1920, 1080], "total": 26.5,
  "languages": ["ko", "en"], "formats": ["16:9", "9:16"],
  "scenes": [
    {"id": "s01", "start": 0.0, "duration": 4.0, "engine": "blender",
     "intent": "3D wordmark reveal, product name", "beats": ["b01"],
     "inputs": {"text": "Acme", "font": "assets/brand.ttf"}},
    {"id": "s02", "start": 4.0, "duration": 9.5, "engine": "recording",
     "intent": "sign-up flow, camera follows the form", "beats": ["b02", "b03"],
     "inputs": {"flow": "signup", "segments": {"ko": {"in": 1.2, "out": 10.7, "speed": 1.0},
                                              "en": {"in": 1.0, "out": 10.5, "speed": 1.0}}}},
    {"id": "s03", "start": 13.5, "duration": 7.0, "engine": "blender",
     "intent": "phone hero shot, match-cuts into s04", "beats": ["b04"],
     "inputs": {"device": "phone", "flow": "signup", "segments": {"ko": {"in": 40.0, "out": 47.0, "speed": 1.0},
                                                                 "en": {"in": 38.5, "out": 45.5, "speed": 1.0}}}},
    {"id": "s04", "start": 20.5, "duration": 6.0, "engine": "hyperframes",
     "intent": "three feature cards, kinetic type", "beats": ["b05"], "inputs": {"claims": ["c01"]}}
  ]
}
```

- `engine` is one of `hyperframes`, `recording`, `blender`, `remotion`, `manim`, `isometric`, `three`,
  `stock`. Pick it with `engine-routing.md`.
- `shot` (every scene, from `toolkit:video-studio-shotcraft`) is
  `{"card": "<category>/<card>", "energy": 1-5, "shot_size": "wide|medium|close|macro",
  "camera": "static|push|pull|pan|orbit|track|handheld", "hero": true|false, "purpose": "<one sentence>",
  "subject": "<primary visual subject>"}`. `shot.signature: true` marks a scene that carries the Signature device. `sfx` (optional) is
  `[{"t": <s into the scene>, "file": "sfx/<f>"}]`: `t` is when the file starts playing, already moved
  earlier by the file's peak; `file` is relative to `videos/<slug>/` and is copied into each
  `hf*/assets/sfx/` at stage 9 (credits in `sfx/credits.json`).
  `storyboard_lint.py` in that worker reads these; the storyboard is not approved until it passes.
- `size` is the primary format's: 16:9 is `[1920, 1080]`, 9:16 is `[1080, 1920]`, 1:1 is `[1080, 1080]`.
- `beats` lists the narration beats spoken over the scene. With narration on, `duration` is at least
  the longest of those beats across languages (`timing.json`) plus about 0.4 s of air at each end. With
  narration off, `beats` is `[]` and you split the brief's length across scenes: each scene gets at
  least the reading time of its on-screen copy (about 4 Korean characters or 2.5 English words per
  second, plus 1 s), footage scenes get the time their action needs, and the rest is pacing. The same
  reading time is the floor for every content change inside a scene, narration or not and music or not:
  a new line, card or screen stays until it can be read, and no shot that carries new information is
  shorter than 1 s. Music moves a change to the next bar; it never shortens one.
- `start` of each scene is the previous scene's `start + duration`; transitions overlap inside
  HyperFrames and do not change these numbers. `total` is the last scene's end.
- A scene that shows footage (a `recording` scene, or a `blender` mockup screen) names its `flow` and,
  per language, the segment of `recordings/<lang>/<flow>.mp4`: `in`, `out` in seconds and `speed`
  (1.0 real time; above 1 for a sped-up montage), with `(out - in) / speed` equal to `duration`. A
  segment from a mobile slow take adds `"take": "<flow>.slow"` and divides its speed by the take's
  `time_scale` (3.0 is real time at 1/3). This is what makes a scene reproducible. A language with no segment uses the primary language's footage. A
  montage gives a list of segments instead of one; their lengths add up to `duration`.
- `technique` (optional; `hyperframes` scenes, and `recording` scenes for the motion layer over or around the footage) is `{"demo": "<library id>", "how": "<one sentence>"}`
  from `toolkit:video-studio-motion`: which demo's technique the scene borrows, written without the
  demo's subject. A scene may list two demos as `"demo": "<id>, <id>"`.
- `seam` (every scene after the first) is how the cut into the scene is made:
  `{"type": "match|cover|curve|hard", "carrier": "<what stays put across the cut>"}`. `match`: one thing
  sits at the same rectangle on both sides (the device frame, a card, the footage's own first or last
  frame as a still) and only its content changes; name it in `carrier`. `cover`: the look's transition
  material hides the cut by covering the whole frame on the cut frame. `curve`: both sides move the same
  way and the cut falls mid-move. `hard`: a still cut on a bar, meant as a jolt. Choose in this order
  wherever either side shows footage: `match` when the product is on both sides or the graphic scene can
  bring the device in before the cut, else `cover`. This wins over everything below: no seam into or out
  of footage is `curve` or `hard`, the hook's included. A Blender device shot counts as footage; it is
  rendered transparent over the kit's ground, so its seam from a graphic scene is `match` with the ground
  as carrier, and the device enters by its own turn. `curve` and `hard` are for cuts between two graphic
  scenes; `hard`, a jolt for the hook or a punchline, on at most a third of the seams. `composite.md` "Seams"
  says how each is built, and the judge's gate G8 measures `match` and `cover` on the render.
- `inputs.vo` (narration on) maps each beat of the scene to its start inside the scene, in seconds,
  written at stage 5; stage 8 clips are timed to it and stage 9 places `vo-<beat id>` there.
- `inputs.claims` lists the claims a scene states, so a reviewer can find the source of every line.
- `fps` is 30 unless the user asked otherwise, and 60 when a scene shows mobile app footage: slow takes
  carry about 60 real frames a second, and 30 would throw half of them away. Recordings are 60 fps;
  HyperFrames resamples them, but Blender cannot, so footage is always cut at the storyboard fps before
  any engine uses it.

## recordings/<lang>/<flow>.json

Written by `video-studio-record` for every flow, web or mobile:
`{video, fps, size, duration, steps: [{i, label, action, t, box}]}`. `t` is seconds into the mp4; `box`
is the target in 0..1 of the frame. Mobile captures have `"steps": []` and no `.flow.json`; their
usable moments come back in the record report and go into the storyboard segments. A mobile slow take
is `recordings/<lang>/<flow>.slow.mp4` (with its `.mov`), and its json adds `"time_scale": 0.3333`.

## clips/

Stock clips are `clips/<id>-stock[-<ratio>].mp4` (h264, no audio), credited in `stock/credits.json`;
a `stock` scene may give `inputs.stock: {"query", "kind": "video|image", "start"}`; a `three` scene
carries `"three": {"recipe", "look", "lighting", "how"}` from `video-studio-3dscene` and, when rendered as a
clip, is `clips/<id>-3d[-<ratio>][.<lang>].(mp4|webm)`; isometric clips are
`clips/<id>-iso[-<ratio>][.<lang>].(mp4|webm)`. An `isometric` scene gives `inputs.concept` (what the machine explains),
`inputs.facts` (fact or claim ids) and `inputs.vo` (each beat's start in the scene, the same offsets the
`vo-<beat>` audio gets in HyperFrames; without it the worker assumes the first beat at 0.4 s and the rest
back to back). Footage cuts are `clips/<id>-rec.<lang>.mp4`, each with `clips/<id>-rec.<lang>.camera.json` from
`camera_plan.cjs` (and its `.retimed.` variants when idle time was compressed). Engine clips are
`clips/<id>-<name>[-<ratio>].(mp4|webm)`, with `-9x16` or `-1x1` for a render made for that ratio and
a `.<lang>` before the extension when the clip shows language-dependent text or footage
(`clips/s02-phone-9x16.en.webm`). A Blender hero shot also writes its full file name plus `.handoff.json`
(`clips/s02-phone.ko.webm.handoff.json`), the final frame's screen rectangle for the match-cut.
`clips/<id>-rec.<lang>.taps.json` holds a recording scene's taps and focus boxes in clip time:
`[{"t": 0.534, "x": 0.394, "y": 0.6}, {"t": 2.0, "x": 0.5, "y": 0.4, "w": 0.6, "h": 0.2}]`, positions
in 0..1 of the frame, `w` and `h` only on a focus box. The handoff file is
`{"x", "y", "w", "h", "corner_radius_px", "frame", "settle_frame"}` in the clip's pixels and frames.

```json
{"clips": [{"id": "s01", "engine": "blender", "path": "clips/s01-title.webm", "lang": null,
            "ratio": "16:9", "duration": 4.0, "fps": 30, "size": [1920, 1080], "alpha": true}]}
```

`manifest.json` has one row per rendered file. `alpha: true` clips are VP9 webm with an alpha channel;
HyperFrames plays them as layered `<video>` elements. Every other clip is h264 mp4.

## out/

`out/<slug>-<lang>.mp4` for the primary ratio, `out/<slug>-<lang>-<ratio>.mp4` (`9x16`, `1x1`) for the
others. Each matches `storyboard.total` within one frame and carries an audio stream when narration or
music is on.
