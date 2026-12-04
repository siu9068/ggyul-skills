---
name: video-studio
description: >-
  Makes a finished video end to end about the user's project or any topic.
  Project videos: narration in the user's cloned voice in several languages, app recordings with an
  auto-zoom camera, Blender hero shots, music with cuts on its bars, a HyperFrames composite per language
  and ratio, on-screen numbers checked against the code. Any topic: sourced web research, three
  concepts, shot cards, isometric machine explainers, three.js 3D scenes, licensed
  stock footage, a judge loop. Also release videos, App Store previews, ad hooks, thumbnails, SRT,
  and a look modelled on a reference film.
  Use whenever the user wants a video made: "우리 프로젝트 소개 영상 만들어줘", "이 앱 데모 영상 뽑아줘",
  "v1.3 업데이트 영상 만들어줘", "블랙홀이 뭔지 설명하는 영상 만들어줘", "이 영상 느낌으로 우리 앱 영상 만들어줘", "질문 말고 추천대로 알아서 영상 끝까지 만들어줘",
  "make a launch video for this repo". Not for one HyperFrames title card (that tool's skill), slides
  (slide-creator), or one stage alone: recording, narration, concepts, shots, a Blender or 3D scene, a
  review (the video-studio-* worker).
---

# video-studio

One video, many engines, one look. HyperFrames composites everything; the other engines each make the
clips they are best at, chosen per scene. The stages hand files to each other under `videos/<slug>/`,
so any stage can be re-run alone and an interrupted video resumes from disk.

What sets these videos apart, and what each stage protects: the product's real UI in the viewer's own
language, the user's own voice, a camera that follows the action, cuts that land on the music, graphics
that hand over to the real footage without a visible cut, one shot of the product as an object in 3D
space, and no claim on screen that the code does not back.

The subject is either the user's `project` or any other `topic` (a science idea, a history, a how-it-works).
A topic video has no repo to read and no app to record, so its proof and its variety come from elsewhere:
sourced web facts instead of code, a concept chosen from three that differ in kind, a taste profile that
keeps it from looking like the last video, and engines that show the subject itself (a working machine
drawn isometrically, a 3D model, real footage). Both kinds share every stage below; the topic-only steps
say so.

Read [references/handoff.md](references/handoff.md) before stage 1: it holds the folder layout and
every file schema the gates check. Read the others when their stage comes:
[engine-routing.md](references/engine-routing.md) (stage 5), [music.md](references/music.md) (stage 6),
[footage.md](references/footage.md) (stages 7 and 8, any scene that shows the real app),
[composite.md](references/composite.md) (stages 9 and 10), [localize.md](references/localize.md)
(more than one language), [formats.md](references/formats.md) (more than one ratio),
[release.md](references/release.md) (release mode), [reference.md](references/reference.md) (stage 1,
the user gave a film or images as a model), [polish.md](references/polish.md) (stage 9, grade
and sound design), [deliver.md](references/deliver.md) (stage 10, hook variants, channel end cards,
thumbnails, SRT, loop cut) and [appstore.md](references/appstore.md) (an App Store app preview).

Two path bases appear below. `<skill>` is this SKILL.md's directory (for `scripts/` and
`references/`). Every other path is relative to `videos/<slug>/` in the user's project.
`<PLUGIN_ROOT>` is the newest HyperFrames plugin directory, and `hf <command>` below is the HyperFrames
CLI at that plugin's version, run from the directory the command is about:

```bash
PLUGIN_ROOT=$(ls -d ~/.claude/plugins/cache/hyperframes/hyperframes/*/ | sort -V | tail -1)
hf() { HYPERFRAMES_SKIP_SKILLS=1 HYPERFRAMES_NO_UPDATE_CHECK=1 npx --yes "hyperframes@$(basename "$PLUGIN_ROOT")" "$@"; }
```

Use this form, not the plugin's own launcher (`plugin-cli.mjs`): on 0.9.33 the launcher started the CLI
from another folder, so `cd hf && hf check` looked for the project in your home directory. This form
works on every version.

Every step marked **Skill** is a Skill tool call with that exact name. Read that skill's `SKILL.md`
and follow it instead when the runtime has no Skill tool, or when setup installed the skill during this
session (new skills load only in the next session): look in `~/.claude/skills/<name>/` and
`~/.agents/skills/<name>/`. Do the same when a worker named here is missing from the Skill list, or the
cached plugin (`~/.claude/plugins/cache/ggyul-skills/toolkit/<hash>/`) is older than the repo or
marketplace version, since the Skill tool keeps serving that old cache: read the worker's SKILL.md from
the newest source (the repo checkout when the user works in it, else the newest cache dir), and tell
the user once to update the plugin (`/plugin` update) so the next session loads it. Workers of this set are `toolkit:` skills; HyperFrames skills are
`hyperframes:` skills; `technical-video-script`, `remotion-*` and `manim*` are global skills without a
prefix.

When an input is missing or ambiguous anywhere in this flow: ask, or use a sensible default and state
it in the next message. Never stall silently.

Auto mode: when the user wants the video made on your recommendations without the usual questions
("추천대로 해줘", "알아서 끝까지", "질문 없이", "auto mode"), or `brief.md` says `Run: auto`, read
[references/auto.md](references/auto.md) before stage 1. It replaces every stop below with its
recommended answer after one start confirmation; only the narration cost and the judge calls still ask.

## Checklist

1. Context, brief and concept
2. Toolchain, core
3. Script and claims
4. Narration (narration on)
5. Storyboard, then toolchain for the chosen engines
6. Music and beat grid (music on)
7. Recordings
8. Clips and camera
9. Composite
10. Render and review
11. Report

## Time: what runs while something else waits

Most of a run is waiting, and most of the waiting is stage 7: a measured 30 s app video took 76 minutes,
57 of them recording and finding moments, 6 compositing and 7 rendering and reviewing. So the order above
is the order of approvals, not a queue:

- Log every stage: `echo "$(date +%s) <stage> start" >> timings.log` when it starts and the same with
  `end` when its gate passes. The report prints minutes per stage from this file, so a slow stage is seen
  and not guessed.
- Stage 7 runs in the background from the moment the storyboard is approved. Builds, simulator and
  emulator takes and re-encodes are long commands with nothing to decide while they run: start each with
  the Bash tool's background mode (or one subagent per platform when the Agent tool exists), iOS and
  Android at the same time since they are separate devices. Languages on one device stay in sequence.
- While takes run, do everything that needs no footage: stage 6 (music, beat grid), `hf init`, fonts,
  grade and sound effects, the look kit and every scene that shows no footage (stage 9). Footage scenes
  wait for their segments; nothing else does.
- Stage 8 engine clips and stage 9 scene builds are independent per scene: with the Agent tool, send one
  subagent per scene in a single message, each writing only its own clip or `compositions/<id>.html`. You
  keep `clips/manifest.json` and `index.html`.
- Renders are the exception: never two at once. HyperFrames holds a render lock because renders side by
  side starve each other; it already spreads one render over its workers.
- Do not make again what is on disk and still matches its inputs: narration wavs whose beat text is
  unchanged, takes (stage 7), engine clips whose scene row is unchanged, bakes under `assets/bake/`.

## 1. Context, brief and concept

Decide Subject first: `project` when the video is about this repo or its product, `topic` for anything
else (the request names a subject the repo does not contain, or there is no repo). Ask only when it is
unclear.

Project: read the project first so the questions are few and specific: README, `package.json` or equivalent,
the app's routes or screens, store metadata, any design tokens or brand files, the logo, and the tags
and recent history (`git describe --tags`, `git log --oneline -20`). Then ask everything the brief needs
in one message (the headings in `handoff.md` "brief.md"), proposing a default for each from what you
read. Narration on or off is always asked, never defaulted: it is the user's own voice. Mode is
`release` when the user asked for an update or release video; then follow `release.md` alongside these
stages. Propose the extras that fit the purpose under `Deliverables`: an App Store preview for an iOS
app with a store page, hook variants when the video will run as an ad, end cards per channel when it
is posted in more than one place, thumbnails always. Write `brief.md`.

Topic: ask the brief headings that apply (Purpose, Audience, Length, Formats, Languages, Tone, Narration,
Music, Brand, Call to action, Deliverables) in one message, Recording `none`, Brand from the user's channel or
a neutral default; write `brief.md` with Subject `topic` and the answers. When the user gives a site or
channel URL for the look, run
`node <skill>/scripts/brand.mjs <url> brand/` and read `brand/BRAND.md` and `brand/board.png` for colours,
fonts and logo.

Then **Skill** `toolkit:video-studio-concept` with the slug, `brief.md` and who picks (`user` unless the
user said to decide alone). Run it for every topic video, and for a project video when the user wants
something less standard than a promo. It writes `research.json`, `concepts.md`, and the Angle, Structure,
Taste, Signature device, Promise and Beat buys headings. Show the three concepts in a short table and
wait for the pick; the chosen concept steers every later stage.

When the user points at a film or images as a model ("이 영상처럼", a link, a file), follow
[references/reference.md](references/reference.md) before the concept: it measures the reference and
writes `reference/REFERENCE.md`, the lines this video borrows, which every later look decision reads.

Before the concept or the story is chosen, read `videos/ledger.md` (one row per finished video; stage 11
writes it). When it is missing, read the last five sibling videos instead: each `videos/*/brief.md`
(Angle, Structure, Signature device), `story.md` when there is one, and the `technique` demos in its
`storyboard.json`. The new video differs from each of the last three in what a viewer would notice with
the sound off: its structure or hook pattern, its opening picture, and its signature look (the material
and the demos that carry it). A video on a subject the ledger already has also takes a new angle,
protagonist and situation; the same feature may return, the same story may not. Hand the last three rows
to the concept worker, to stage 5's technique search (`--exclude` their look demos) and to shotcraft
(it avoids the card they used for the same role). What stays the same on purpose is the brand
(colours, fonts, logo) and the house rules of this skill. The variety is between videos: inside one video
there is still one look, one transition material and one type treatment, because scenes that each look
different read as careless, not as varied.

A request for only an extra on a finished video (an App Store preview from the promo, more hooks) reads
the existing `brief.md`, `storyboard.json` and projects, and goes straight to that part of stage 10.

## 2. Toolchain, core

**Skill** `toolkit:video-studio-setup` for the core group. It confirms with the user before installing
anything. When music is on, call setup again for the music group (`yt-dlp`, the fallback source in
`music.md`); MusicGen is installed only if stage 6 ends up generating. Engine tools are
checked after the storyboard, when it is known which engines this video uses.

## 3. Script and claims

**Skill** `technical-video-script` with the brief: purpose, audience, length as the runtime budget,
the primary language, and that narration is on or off (off: the script carries on-screen text instead
of a voiceover column). Hand it the brief's answers so its interview only asks what the brief leaves
open. It is written for developer videos; for a consumer promo or store video, take its hook, beat
sheet and runtime budget, and skip chapters, code-on-screen pacing, the YouTube description and its
`devrel-context.md` memory file unless the user wants them. When `brief.md` has Beat buys, hand them over
as the beat sheet: one beat per line, each delivering what its line says it buys, in the chosen Structure. Number the beat sheet rows `b01`, `b02`,
...; narration and the storyboard refer to beats by these ids, with narration on or off. Save it as
`script.md`, then write `script.<lang>.md` for each other language as `localize.md` says.

While the script is fresh, write `claims.json` (topic videos: keep the `cf*` claims the concept worker
wrote, and source any new factual line from `research.json` as `url:<url>` with `evidence` taken from the
fact's `quote`, or research it now and add the fact with its quote there first): every factual statement in it (counts, limits, prices,
speeds, "no sign-up", platform support) gets a claim whose `source` and `evidence` you found in the
code, store metadata or a commit. A statement you cannot source is rewritten or cut now, before anyone
records or renders it. When captions are on, the spoken wording reaches the screen too ("약 70만
킬로미터" beside the on-screen "70만 km"), so give each such claim a twin with the spoken text, the same
`source` and `evidence` and the id plus `-vo` (`cf09-vo`); never put the spoken form in `allow`. Run `python3 <skill>/scripts/claims.py . ` from `videos/<slug>/` (add `--project <root>` when the
project is not a git repository) to check the
sources (no HyperFrames project exists yet, so only sources are checked here).

The user approves the script at stage 4's gate when narration is on, or together with the storyboard
at stage 5 when it is off, so there is no separate stop here.

## 4. Narration (only when on)

Per language: write `narration/<lang>/beats.json` from that script's narration column, then **Skill**
`toolkit:video-studio-narrate` with that file and `narration/<lang>/` as the output. Its gate shows the
text and the character count and waits for the user, so the script is approved there. For a language other than the
primary, synthesize one beat first and check it, as `localize.md` says.

## 5. Storyboard

Split the script into scenes and pick an engine per scene with `engine-routing.md`, its "One 3D shot"
default included. Durations and size follow `handoff.md` "storyboard.json"; list `languages` and
`formats` from the brief. Write `storyboard.json` and show it to the user as a table (id, seconds,
engine, intent, seam, claims), with the
script beside it when narration is off. The durations approved here are the video's timing; later
stages fit footage to them.

Give the video one signature look and the scenes that carry it a technique: titles, the hook, kinetic
type, transitions and explainer scenes on `hyperframes` whose intent asks for more than cards and text
(a hand-made look, a material, a simulation, expressive type, an impact beat). A `recording` scene
whose intent puts motion over or around the footage (lettering, a burst, speech balloons, a moving
background behind the device) gets a technique for that layer too: in an app video most scenes are
recordings, and without it their motion is never built or checked by the motion worker. Choose the
signature look from demos the last three ledger rows did not use as their look; helper techniques (an
impact kit, captions) may return. For each, run steps 1 to 5
of **Skill** `toolkit:video-studio-motion` (it searches its 166-demo library and reads the notes) and add
`"technique": {"demo": "<id>", "how": "<one sentence>"}` to the scene. Show the demo id and the sentence
as a column in the table, so the user approves the look with the timing.

Every scene then gets a shot: **Skill** `toolkit:video-studio-shotcraft` in `shots` mode with
`storyboard.json`, `brief.md`, the timing files and the last three ledger rows. It writes `shot` per scene and loops on its storyboard
lint until it passes. After the user's yes below, call it again in `sfx` mode with the download answer;
it writes the `sfx` cues and files into `sfx/`. Show the shot card and energy as
columns of the table too, so the user approves timing, technique and shot together.

Then give every scene after the first its `seam` (`handoff.md` "storyboard.json"), now and not at
composite: a `match` needs both scenes laid out for it, the graphic scene ending on the rectangle the
footage starts in. Wherever a cut has footage on either side, the first choice is `match`, with the
carrier named; `cover` is for a change of world. The shipped videos that skipped this step cut from
graphics to the phone under a band that hid a third of the frame.

With narration on, fix where each beat starts inside its scene now: write `inputs.vo` (`{"b03": 0.4,
"b04": 3.1}`) on every scene that has beats, from `timing.json` with about 0.4 s of air before the first
beat and the beat gaps the script wants. Stage 8 workers time their motion to these offsets and stage 9
places each `vo-<beat id>` audio at exactly them.

Ask for every outside action of this video in the same message as the storyboard approval, so no worker
stops for them later (what still stops on its own: the narration gate, a setup install, and a debug
time-scale hook the record worker needs added to the app): the music track (YouTube Audio Library in the user's browser, else a `yt-dlp`
download from a free-use channel, as `music.md` says), sound-effect downloads (Freesound), stock downloads (with the count and licence
types), the three.js download when a scene is `three`, and the judge's headless model calls (about one
per scene per round plus one for the whole film, up to its round cap; or the film call alone, one a
round, when the user wants fewer). Pass each answer to the worker that needs it; a worker given
approval does not ask again, and a declined item is skipped (judge off, no sfx) or changes the scene's
engine.

Then **Skill** `toolkit:video-studio-setup` again for the engine groups the storyboard uses: blender, web recording (Playwright), iOS recording (Xcode) or Android recording (adb), remotion or
manim only when the user named that engine, plus deliver (zbar) when the
brief asks for end cards with QR codes. Skip groups nothing uses.

## 6. Music and beat grid (only when music on)

Follow [references/music.md](references/music.md). In short: get a whole track (the user's library, the
YouTube Audio Library, `yt-dlp`, generating last), let `scripts/music_fit.py` find where the track lifts
and start the bed so that lift lands on the peak scene, then `scripts/beat_snap.py` moves the cuts onto
its bar lines. It leaves `hf/assets/bgm/track.wav`, `grid.json` and `credits.json`. Tell the user the
track, its source and whether it needs credit.

## 7. Recordings (skip when no scene shows footage)

Read [references/footage.md](references/footage.md) first: it covers reusing an earlier take, what the
record worker must be told, slow takes for moving screens, and how segments are chosen.

Per language: **Skill** `toolkit:video-studio-record` with the flow list, what each must show, the exact
on-screen data the story needs, the language's locale, and `recordings/<lang>/` as output. Then fill each
footage scene's `segments.<lang>` in `storyboard.json` (`in`, `out`, `speed`) so `(out - in) / speed`
equals the approved duration. When the footage cannot fill it, change that scene's duration, recompute
`start` and `total`, tell the user every scene whose duration changed, and re-run the snap and the fade
in `music.md`.

## 8. Clips and camera

Per scene, by engine; independent scenes can run in parallel. You own `clips/manifest.json`: workers
report their clip, and you add one row per file after it passes, so parallel runs never write the file
at the same time.

- `recording` scenes and `blender` mockup screens: cut the footage with `scripts/footage_cut.py`, then
  plan the camera for every recording cut with `scripts/camera_plan.cjs`, as `footage.md` "Cuts" and
  "Camera" say. On a re-run, keep camera blocks the user already approved.
- `blender`: **Skill** `toolkit:video-studio-blender` with the scene inputs, duration, storyboard fps,
  one render per ratio in `formats` (size from `formats.md`), `clips/<id>-rec.<lang>.mp4` as `--video`
  for a mockup, and `clips/<id>-<name>[-<ratio>][.<lang>].(mp4|webm)` as output. A phone shot that hands over to a
  flat recording scene uses the hero move, which writes `<clip>.handoff.json`.
- `remotion`, `manim` (only when the user named the engine): follow `engine-routing.md`, once per ratio and
  per language when the clip shows text.
- `isometric`: **Skill** `toolkit:video-studio-isometric` per scene and ratio, and per language when the
  machine carries text or its timing follows that language's narration, with the scene's `inputs.vo`, as
  `engine-routing.md` says.
- `stock`: **Skill** `toolkit:video-studio-stock` per scene and ratio, with the stage 5 download approval.
- `three`: built at stage 9 by its worker, unless the scene must be a layered clip; then **Skill**
  `toolkit:video-studio-3dscene` with `--clip` and the stage 5 download approval here.
- `hyperframes`: nothing here; built at stage 9.


## 9. Composite

**Skill** `hyperframes:hyperframes` and build `hf/` (primary ratio) from the storyboard: one
sub-composition per scene. The approved storyboard is the spec: skip that skill's three storylines and
`SPEC.md`, keep its lint, check and snapshot loop. Copy every file listed in `clips/manifest.json` into
`hf/assets/clips/` (again after any re-cut) and narration wavs into `hf/assets/narration/<lang>/`.

Read [references/composite.md](references/composite.md) before building: it holds what the hyperframes
skill cannot infer and what earlier videos got wrong without it. Variables per language, the camera
wrapper and highlights on recordings, the match-cut after a hero shot, caption colours, audio placement
and `data-duration`, the one grade, the house craft guides and the seam gate. Hand the hyperframes skill
`storyboard.json` as the scene list and timing source and `hf/assets/bgm/grid.json` as the beat grid.

Scenes are built one at a time by the worker that owns them:

- `three` scenes: **Skill** `toolkit:video-studio-3dscene` per scene and per ratio project, with the scene
  row, fps, size, brand, `claims.json`, `research.json`, `timing.json` and the stage 5 download approval;
  the first ratio's `three` choice (recipe, look) stays for the other ratios. It writes the sub-composition;
  on failure, rebuild the scene as `hyperframes` with a `technique` and tell the user.
- The look kit comes before any scene: when two or more scenes carry a `technique`, call **Skill**
  `toolkit:video-studio-motion` once in `kit` mode with every technique row, the brand and the ledger
  rows. It builds what the scenes share (background, type treatment, the one transition, palette
  constants, and for an app video the device frame and the cover that the seams use) and returns style
  frames, one still per scene family at its peak. Read them at phone size
  and fix the kit there; a look fixed on three stills costs seconds, the same fix after a full render
  costs a round.
- Scenes with a `technique`, recording scenes included: **Skill** `toolkit:video-studio-motion` per scene and per ratio project, with
  the scene row, its shot card file (`shot.card` under the shotcraft skill's `library/shots/`, the motion
  the scene was approved with), the kit, fps, size, brand, `timing.json` and the beat grid. Do not write all scenes
  from one generator script and review them only on the full render: each scene is built and its frames
  read on its own (the worker's step 8). It writes that scene's
  sub-composition and reports `video-studio-motion: OK` with a seek determinism check; on `FAIL`, build
  the scene as a plain HyperFrames scene and tell the user.


Before the first full render, check every `match` and `cover` seam on its pair of frames as
`composite.md` "Seams" says; a seam fixed on two stills costs seconds.

Finish the primary project with `hf check --json` and `python3 <skill>/scripts/claims.py .`. Then build
each other ratio as `formats.md` says and check it the same way. Stop the servers `hf check` leaves
behind with the command in `composite.md` "Cleanup".

## 10. Render and review

Render the primary language and ratio once, then **Skill** `toolkit:video-studio-judge` with that render,
`hf/`, the stage 5 judge approval, backend `claude` (or `codex` when the user asked) and whether target
mode is on. When the user declined the judge calls, call it anyway for its gates: they are measured
from the file, cost nothing and catch what a plan cannot (an empty third of the frame, a strobe, a dead
end hold, a seam meant to hide its cut that shows it). It runs the mechanical gates, the per-scene judge and one call on the film as a whole, and
gives each scene a status. Film gaps go to the scenes they name; one with no scenes changes what the
scenes share, so it goes to the look kit. When an earlier delivered version of this video exists, or
`videos/ledger.md` has a finished video of the same product, pass its mp4 as `--baseline`: the judge
then says whether this film is better, the same or worse than that one, on the frames. `continue`: send each gap to that scene's engine or worker (the gap's
engine hint), re-render the scene and judge again. After the first full draft, every check of a fix is
a span render of the changed scenes (`hf render --start <s> --end <e>`, the judge's `--render-cmd
--scenes`), never the whole film; the whole film renders again once, for delivery. `restructure`: the change is a new camera, technique
or engine; show the changed storyboard rows and get a yes before rebuilding. `ask`: show the user that
scene's frames, score and gaps and follow their answer. A `PLAN` reply (no approval reached it) is
shown to the user and re-run with `--yes` after their yes.


Then the review frames (`composite.md` "Review frames"): read them for the primary language and ratio
and fix every frame that is empty, cut off or unreadable before the user sees it. Start the Studio
preview (`hf preview`), give the user its URL and wait for their go, unless they asked for no stops: hand
edits in Studio are cheaper before the final renders. Then render every language and ratio and bring each
file to the delivery loudness, as `composite.md` "Delivery renders" says.

Then the brief's `Deliverables`, each from the approved projects: hook variants, channel end cards,
thumbnails, SRT and the loop cut as `deliver.md` says, and the App Store preview as `appstore.md`
says (its storyboard is shown to the user like stage 5's). Ask for app ids, provider tokens and landing
URLs the project does not contain before rendering an end card.

## Gates

Each stage's output is checked before the next starts. Checks are on presence and shape only; each
worker checks its own internals.

| After | Pass when | On failure |
|---|---|---|
| 1 | `brief.md` has every heading filled, Subject and Promise included; topic videos (or a project video that ran the concept worker): concept reports `OK`, `check_research.py` passes, and the user picked a concept in this turn (or asked the worker to pick and saw its pick) | Ask for the missing ones; on a concept `FAIL`, show its error and ask whether to research again or narrow the topic |
| 2, 5 | setup reports `OK`. `restart needed: yes` is fine: use the read-the-SKILL.md fallback above for the new skills | `PARTIAL`: continue only if every missing item belongs to a group this video does not use, else stop and report. `DECLINED`: stop |
| 3 | `script.md` (and each `script.<lang>.md`) has a beat sheet with ids `b01`...; `claims.py` reports no `bad_claims` | Fix or cut the unsourced statement in the script, then re-check |
| 4 | narration off: skipped. On: narrate reports `OK` or `SKIPPED` per language and each `timing.json` lists every beat id | `flagged` beats: show them, continue unless the user wants them redone. `DECLINED`: ask whether to continue without narration (or without that language). `FAIL`: show its error line and stop |
| 5 | Storyboard shown and the user said yes in this turn (auto mode: shown, and the start confirmation is the yes); every scene has an engine from the routing table and a `shot`, and every scene after the first a `seam`; shotcraft's `storyboard_lint.py` printed `pass`, or shotcraft reported `REVISE` and the user accepted the listed issues | Revise and show again. Rendering costs minutes per scene, so no stage 6 without this yes |
| 6 | music off: skipped. On: `hf/assets/bgm/track.wav` lasts `total`, `hf/assets/bgm/credits.json` names the source and licence, `hf/assets/bgm/grid.json` exists, `storyboard.json` has `"beat_snapped": true`, or `false` for a bed with a weak pulse the user was told about | Weak pulse: continue unsnapped and say so. No free track found: say which searches ran, then generate as `music.md` "Generate" says |
| 7 | no footage scenes: skipped. Otherwise record reports `OK` with an mp4 and json per flow and language, and every footage scene has a segment per language that has footage | record `FAIL`: web, re-run that flow once after fixing the failing step; mobile, re-take once. Still failing, ask whether to replace the scene with a HyperFrames mock |
| 8 | every non-HyperFrames scene has a manifest row (with `lang` and `ratio`, which you fill) per language and ratio it needs, whose file exists; a retimed cut is listed by its `.retimed.` file; every recording scene's cut has a `.camera.json` from a run that printed `"ok": true` | A worker or script `FAIL`: re-run that scene's engine once; still failing, fall back to `hyperframes` for it and tell the user. Exceptions: isometric `FAIL` because the concept has no mechanism goes straight to `three` or `hyperframes` without a re-run; stock with no usable licensed result is never redrawn as a fake real place: ask the user for another query, their own footage, or a different scene |
| 9 | `hf check --json` reports no errors in every ratio project; every project has `variables/<lang>.json` per language with a `lang` key; every narration and sound-effect `<audio>` has `data-duration`; `claims.py` reports `ok`; every scene with a `technique` reported `video-studio-motion: OK` and every `three` scene `video-studio-3dscene: OK`, or was rebuilt plain and the user told | Fix what they name and re-check. An unclaimed number is sourced or removed, never added to `allow` to pass. `unused_claims` is information: a claim shown only inside a Remotion or Blender clip appears there, which is fine |
| 10 | judge reported `OK` (done, or the user saw the open gaps at its round cap), `OK gates only` when the calls were declined, or judge `FAIL` was shown and the user chose to review by snapshots only; every gate FAIL (G7 and G8 included) is fixed or the user accepted it by name; the film call did not say `worse` than the version before, or the user saw both sets of sheets and chose; the user gave the go on the preview (or asked for no stops); every `out/` file exists and went through `loudness.py`, duration within one frame of `storyboard.total` (its own storyboard's for an App Store preview or loop cut), an audio stream when narration or music is on; every App Store preview passes `appstore_check.py`; every `srt.py` run printed `"ok": true`; `claims.py` still `ok` with the overlays | Apply the user's notes, re-check, re-render |

## 11. Report

Handle `.gitignore` as `handoff.md` says (add the lines, or list them for the user). Append this video's
row to `videos/ledger.md` (create it with the header when missing), so the next video can differ from it:

```
| date | slug | subject | structure | hook pattern: hook line | protagonist, situation | look: material, demos | transition | music | shots: hook <card>, peak <card>, close <card> |
```

`shots` are the `shot.card` of the first scene, the scene with the highest `shot.energy` and the last
scene. Then run `python3 <skill>/scripts/finish.py .` from `videos/<slug>/`: it checks what the end of a
long run forgets (timings, the ledger row, the gates file, a lint that timed out into an empty file,
music credits, delivery loudness). Fix what it lists; `DONE` needs its `"ok": true`, and its `gate_fails`
go in the report unless the user accepted them.

Then report:

```
video-studio: DONE | STOPPED at <stage>
videos: out/<slug>-<lang>[-<ratio>].mp4 ...   <duration> s  <fps> fps
subject: project | topic   concept: <chosen concept name> | none   promise: <promise>
scenes: <n> (hyperframes <a>, recording <b>, blender <c>, isometric <f>, three <g>, stock <h>)
shots: <n> cards, lint pass   seams: match <a>, cover <b>, curve <c>, hard <d>   judge: <scenes at or above 8>/<n>, rounds <r>, film <total>/10 <versus> | gates only
credits: music <title, credit line or "none needed"> | stock <n> (<licences>) | sfx <n> | none   (hf/assets/bgm/credits.json, stock/CREDITS.md and sfx/CREDITS.md, for the video description)
motion: <scene id> <demo id>, ... | none
languages: <list>   formats: <list>   claims: <n> sourced
reference: <file or link>, borrowed <n> lines | none
extras: appstore <files> | hooks <ids and angles> | channels <list> | thumbs | srt | loop | none
grade: <preset, intensity, grain>   sfx: <n> cues
narration: on (<n> beats) | off      music: on, <library | audio-library | ytdlp | generated>, <bpm> bpm, starts <ss> s in, lift on <scene>, <k> cuts on bars | off
installed or updated: <items or none>       restart needed: yes | no
gitignore: added | suggest <lines>
studio: the preview command for videos/<slug>/hf, for later hand edits
auto: <each default decided without asking> | off
time: <total> min (<stage> <min>, ... from timings.log; the three longest)   reused: <takes, clips> | none
```

`STOPPED` names the stage, the gate that failed and what the user needs to decide.
