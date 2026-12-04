---
name: video-studio-judge
description: >-
  Reviews a rendered video automatically before the user sees it: mechanical gates on the file, then a scored visual judge per scene.
  Gates: contact sheet, cuts, readable pace (no beat-strobe cuts), end hold, empty frames, LUFS and true peak (ffmpeg), plus a DOM lint of the HyperFrames project for AI-default page chrome (corner labels, kickers, counters, progress bars, deck layouts).
  Judge: a fresh-context claude -p (or codex) scores each scene out of 10 from start, mid, end and cut frames against brief.md Taste, Signature device and the shot purpose, and returns fixes per engine.
  Use when a render needs a quality pass or a judge loop: "렌더 결과 자동으로 검수해줘", "씬별로 점수 매기고 고칠 점 뽑아줘", "엔딩 홀드랑 라우드니스 체크해줘", "judge scene s03 again after the re-render", "run the visual review loop on this draft".
  A whole video request goes through video-studio, which calls this before the preview. On-screen claim checking is video-studio's claims.py. Not for web UI or Impeccable review. It never edits scenes: the engine workers do.
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

# video-studio-judge

Three layers look at a render before the user does. The gates are facts measured from the file and the
DOM: they pass or fail. The scene judge is a scored opinion per scene from a model that has never seen
how the scene was made. The film judge is one more call on contact sheets of every scene: whether the
scenes are one film, and whether this version beats the one before. Run the gates first; a render that
fails them wastes judge calls.

Quality is decided here, on rendered frames. A storyboard that satisfied every plan rule once produced a
worse film than the plan it replaced, so no check on plan text stands in for these.

`<skill>` is this SKILL.md's directory. `V=videos/<slug>` is the video directory from video-studio's
`handoff.md`. Everything this skill writes goes under `$V/review/`. It never edits a scene: gaps go
back to the engine worker that made the scene, through video-studio.

`hf` is the HyperFrames CLI run from its plugin, as a shell function:

```bash
PLUGIN_ROOT=$(ls -d ~/.claude/plugins/cache/hyperframes/hyperframes/*/ | sort -V | tail -1)
hf() { HYPERFRAMES_SKIP_SKILLS=1 HYPERFRAMES_NO_UPDATE_CHECK=1 npx --yes "hyperframes@$(basename "$PLUGIN_ROOT")" "$@"; }   # not plugin-cli.mjs: since 0.9.33 it runs the CLI from another folder and the project is not found
```

## Inputs

From video-studio, before the Studio preview at stage 10: `$V`, the HyperFrames project for the
primary ratio (`$V/hf`), the render to judge (or none yet), whether the user already approved the
judge calls, the backend (`claude` unless the user chose `codex`), and whether target mode is on.
`storyboard.json` gives scene ids, starts, durations, engines and `shot`; `brief.md` gives Tone,
Brand, Taste and Signature device.

Judge calls declined: the gates cost nothing and still run. Do steps 1 and 2, read the sheets, and
report `OK gates only`.

`$V/review/waived.json` (optional, judge.py `--waive <path>` picks another file): gaps a person checked
and found to be misreads or accepted. video-studio writes it after the user confirms, never on its own:

```json
[{"scene": "s06", "match": "replace", "why": "real NOIRLab Pa 30 footage, human-verified"}]
```

`match` is a case-insensitive substring of a gap's `fix` or its `category`. A waived gap is listed to
the judge as "do not raise again", dropped from the verdict's gaps and ignored by the repeat rule. Keep
`match` specific: "first frame" also waives any other gap whose fix says "first frame".

Standalone (a user hands over an mp4): run step 2 with no `--storyboard`, then write a minimal
`$V/storyboard.json` with one scene per shot between the detected cuts in `review/gates.json`
(`id`, `start`, `duration`, `engine` as the user names it, else `hyperframes`), and ask in one message
for the brief's Tone, Brand colours, Taste and Signature device or judge without them and say so.

## Steps

### 1. Render

Judge the primary language and ratio. Use the render the caller passes (the last delivery render in
`$V/out/` or an earlier draft) whenever it shows the current scenes, and say in the report that no
render was made. A full draft takes 20 to 30 minutes on a 3D-heavy video, most of a round. Render only
when there is no render, or when scenes changed since it:

```bash
eval "$(python3 <skill>/scripts/judge.py $V --render-cmd [--scenes s05,s06])"    # with hf defined as above
```

`--render-cmd` prints `cd $V/hf && hf render ...` and runs nothing. It adds `--variables <file
contents> --strict-variables` only when `hf/variables/<primary lang>.json` is a file: passing them
for a missing file fails the render (EISDIR). With `--scenes` it renders only the span of those scenes plus one
frame on each side (`hf render --start/--end`) to `review/draft-<ids>.mp4`, and prints on stderr the
`--video-start <s>` to pass in step 4: that span's film time, so frame numbers stay film frames. A
two-scene span took 78 s where a 3D-heavy full film takes 20 to 30 minutes. On a short film of plain
HyperFrames scenes it can go the other way (a 3 s span took 37 s, the whole 12 s film 18 s): time one of
each and render the whole draft when that is quicker.

A draft is enough for composition, light, motion and cuts. Judge a delivery render only when the
question is fine detail (banding, soft text).

### 2. Gates

```bash
python3 <skill>/scripts/look.py $V/review/draft.mp4 --out $V/review --storyboard $V/storyboard.json [--expect-audio]
node <skill>/scripts/lint.mjs --project $V/hf --json > $V/review/lint.json
```

`--expect-audio` when narration or music is on. Run look.py on a full render only: a partial span has the
wrong duration and cuts. lint.mjs reads the project, not the render, so run it again after every round
of fixes: a fix can add what it flags (captions moved to a top-left stack are a deck layout, D1), and a
lint left to the end finds that after the round cap. look.py writes `review/gates.json` (G0 render exists,
G2 no empty frame, G3 end hold and final-shot share, G6 readable pace, G7 frame use, G8 seams, plus cuts, still stretches, motion and loudness)
and `review/look/` (`sheet.jpg`, `strips.jpg` with the frames around each cut, `mid.jpg` with the
frames before each cut, `cuts.txt`, `still.txt`). Read `sheet.jpg` and `strips.jpg` yourself.

Motion and the end hold are measured over the picture content: the frame diff divided by the pixels
above the black level, so a camera drifting over a mostly black space frame counts as moving and a
bright UI frame reads as before. The MOTION note also reads the brief's Taste `motion_intensity`
(`--brief`, default `brief.md` next to the storyboard): 1 to 3 expects a calm film below the human band.

lint.mjs starts `hf preview` for the project, waits for the HyperFrames runtime (`__playerReady`,
`__renderReady`), seeks with `window.__player.renderSeek(t)` and reads every visible text block and
shape at about 1.5 samples a second. A plain `file://` index.html cannot be linted: its scenes mount
only through the preview server's runtime. It flags AI-default page chrome: corner micro-labels (C1),
tracked caps labels (C2), chapter counters like `02 / PROOF` (C3), production metadata (C4), header
or footer bars (C6), kickers over headlines (C7), deck layouts (D1), progress bars (P1), letter-typed
headlines (T1) and vibe-coded UI cards (V1 to V5). A flag on an element the scene's `shot.card` asks for
(a progress bar in `transition/line-carry-transition`) is intended: note it and do not report it as a gap. It reads only DOM text: text drawn on a canvas or
inside a Blender or footage clip is not seen. Lint ratios other than the primary one by passing their
project dir; `--port` picks another port when one preview already runs.

What each failure means before the judge runs:

| Failure | Do |
|---|---|
| G0 (blank, no motion, wrong duration, no audio) or G2 (empty frames) | Stop. Route to the scene at those times; re-render; re-run step 2. No judge calls on a broken file |
| G3 end hold over 1.4 s or final shot over 25 % | A gap for the last scene's engine: keep the exit moving or shorten it. A logo hold the brief asks for is fine: say so |
| G6 strobe: 3 or more shots under 1 s in a row (detected changes inside a scene count) longer than 2 s, more than one, or over 30 % short shots | A gap for the scene at those times: the motion steps on every music beat. Change content on bars and hold each line for its reading time (`video-studio-motion` `references/motion-design.md`, Shot length). One textless montage of at most 2 s is a NOTE, not a gap |
| G7 frame use: a scene (or over half the film) leaves a third or more of the frame flat and empty from one edge | A gap for the named scenes. Keep words and the subject where they are safe and fill the band with ground, texture or decoration, or recompose so the subject uses it. In 9:16 at 1080x1920 words and subject stay in y 168 to 1330 (`video-studio` `formats.md`); the band below still gets picture. Negative space the brief asks for is fine: say so |
| G8 seams: a scene whose `seam` is `match` or `cover` shows as a cut (the frames on both sides do not correlate) | A gap for the scene the seam leads into and the one before it. Read that cut's row in `look/strips.jpg`: a `match` whose carrier is not at the same rectangle on both sides, or a `cover` that hides only part of the frame. The fix is video-studio `composite.md` "Seams"; a cover goes to the look kit |
| AUDIO flags: LUFS far from -14, true peak above -1 dBTP, silent tail, dropouts | video-studio's polish stage (mix and limiter), not an engine |
| `lint.json` empty, or lint.mjs exits non-zero (`Runtime.evaluate: timeout`) | The lint did not run, which is not a pass. Run it once more with another `--port <free port>`; still failing, report `lint FAIL (did not run)` with the error line |
| lint FAIL | A gap for the scene that owns the element (its time tells which). Remove the chrome unless the Signature device is exactly that element |
| `detected ... not in storyboard` | A cut inside a scene or a scene that drifted: the judge sees those frames; check the storyboard times |

### 3. Confirm the judge calls

```bash
python3 <skill>/scripts/judge.py $V --video <render> [--video-start <s>] [--scenes s01,s03] [--backend codex] [--target]
                                 [--film-only | --no-film] [--baseline <older mp4>]
```

Without `--yes` it calls nothing and prints the plan: scenes, the round each would run, the number of
headless LLM calls (one per scene plus one for the film, two each when a reply is invalid and retried)
and the target images. A user who wants fewer calls gets `--film-only`: one call a round that still
looks at every scene.
Show that plan and wait for yes, unless video-studio passed that the user already approved the judge
calls. Each call is a full model run on several images, so the count matters to the user.

### 4. Judge

Run the same command with `--yes`. Per scene, judge.py:

1. Cuts the frames into `review/frames/<scene>-r<N>/`: `start`, `q1`, `mid`, `q3`, `end` of the scene,
   `prev-last` and `next-first` across its two cuts, and both sides of up to two cuts inside it. The
   judge sees the motion and both sides of every cut, not one still.
2. Calls a fresh judge with no memory of earlier calls: `claude -p <prompt> --output-format json
   --allowedTools Read --json-schema <schema>` from `$V`, so it reads the PNGs by absolute path; or
   with `--backend codex`, `codex exec --skip-git-repo-check --ephemeral -s read-only --output-schema
   schemas/verdict.schema.json -o <file> -i <png> ...` with the prompt on stdin. The prompt is
   [references/judge-prompt.md](references/judge-prompt.md): composition 0-3, lighting 0-3, craft 0-3,
   details 0-1, total out of 10; motion, continuity and brief fit (Taste numbers, Signature device,
   `shot.purpose`, `shot.subject`) count inside those scores and come back as gaps. On-screen wording,
   numbers and UI accuracy are excluded: `claims.py` and the user's review own them. The prompt
   names the scene's engine. For `stock` it says the scene is real footage: no "replace with real
   footage" gap; the judge looks only at composition, the in and out points and the grade match with
   the neighbouring scenes.
3. Validates the reply against `schemas/verdict.schema.json` and retries once with the error.
   `scene`, `round` and `total` (the sum) are set by the script.
4. Keeps the three most severe gaps (`--max-gaps 3`) and writes `review/<scene>-r<N>.json`, then
   `review/verdict.md` with the gates, the film verdict, every scene's latest scores and status, and
   its gaps. The cap is deliberate: scenes handed nine gaps had seven fixed and scored the same, because
   a fresh judge always finds nine more. Three gaps a round are the ones worth a re-render.

The film call runs beside the scene calls whenever every scene of a full render is judged (no `--scenes`,
no `--video-start`), and alone with `--film-only`. judge.py tiles three frames per scene (early, middle,
late) into `review/film/r<N>/sheet-<k>.jpg`, twelve frames a sheet, and one fresh judge scores them with
[references/film-prompt.md](references/film-prompt.md): `system` 0-3 (one layout grid, type treatment,
palette and transition material), `arc` 0-3 (the frames tell it with the sound off, one peak), `frame`
0-2 (the frame is used, the subject reads at phone size), `distinct` 0-2 (a look of its own, no default
lockup, burst or device-on-pattern). It returns up to five gaps, each naming the scenes to change, in
`review/film-r<N>.json`. No scene call can see any of this: scenes that each score well can still be six
different films.

It also compares. From film round 2 on it gets the previous round's sheets, and with `--baseline <mp4>`
an older file instead: the last delivered version of this video (same frames, so each position shows the
same moment) or an earlier video of the same product (frames evenly spaced). `versus` comes back
`better`, `same` or `worse` with the frames that decide it. More effects are not better: the prompt
tells the judge a cleaner, more consistent film beats a busier one.

From round 2 on, the prompt lists the previous round's gaps as `P1`, `P2`, ... (waived ones left out),
and from round 3 on also the changes earlier rounds asked for, as "made, do not ask to undo": without it
a fresh judge asked for a rim light, then its removal, then the light again. It
points at the previous frames, but does not pass the previous verdict JSON: a judge handed the old
JSON repeated old gaps word for word after they were fixed. The judge first re-verifies each listed gap
against the current frames and answers in `previous`: `{"id": "P1", "status": "fixed" | "open" |
"misread", "evidence": "<frame label>: <what it shows>"}`. Only `open` gaps go back into `gaps`; new
gaps are found fresh. A reply that skips a listed gap is invalid and retried. Verdicts written before
this protocol load with `previous: []`.

Target mode (`--target`): before judging, codex generates `review/target/<scene>.png` once per scene
from the current `mid` frame, the scene's intent and `shot`, and the brief: a real frame of the
finished video (not concept art), brand colours only, no text, logos or UI. The judge then scores
closeness to that frame, with the brief winning where they disagree. When codex is missing or its
`image_generation` feature is off, judge.py says so and judges in absolute mode. A user-supplied
target goes at the same path and is used as is.

### 5. Loop

Status per scene, from its round history (judge.py computes it):

| Status | When | Then |
|---|---|---|
| `done` | total >= 8 | Nothing more for this scene |
| `continue` | below 8, still improving | Route every gap to the scene's engine worker; re-render; re-judge |
| `restructure` | the best of the last two rounds is not 1 point above the round before them, or the round gained less than 1 point and a gap of the previous round was re-verified as `open` (fixed, misread and waived gaps do not count; a scene that rose a full point is still improving) | Stop tweaking. Tell the worker to change the approach: camera, subject, technique, lighting setup or engine |
| `ask` | a restructure bought less than 1 point, or the round cap is reached | Stop. Show the user the scene's frames, score and gaps, and ask whether it is good enough or what is off |

Film gaps: route each to the scenes it names, together with those scenes' own gaps; a gap with no
scenes is a change to what the scenes share (the look kit, the caption style, the transition) and goes
to `toolkit:video-studio-motion` in `kit` mode or to video-studio. After the fixes are in a full
render, run `--film-only` once more: `versus` `worse` means the fixes cost more than they bought. Show
the user both sets of sheets and do not deliver the newer one on your own.

Routing (video-studio does it; this skill names it in the report): `hyperframes` scenes to the
hyperframes skill, or `toolkit:video-studio-motion` when the scene has a `technique`; `blender` to
`toolkit:video-studio-blender`; `recording` to video-studio's footage cut and camera plan; `isometric`,
`three`, `stock` to their workers. Give the worker the verdict JSON path, not a summary. After the
re-render, re-run step 2 on the new file and step 4 with `--scenes` set to the changed scenes only.
When only those scenes changed, render just their span (step 1, `--render-cmd --scenes`) and judge it
with `--video-start`; re-run step 2 once on the next full render.

When a `misread` or an `open` gap looks wrong to you (the frame shows the opposite), show the user that
frame and the gap. If they confirm, add a line to `review/waived.json` with their reason and re-judge;
do not raise the round cap for it.

Hard cap: 3 rounds per scene (`--max-rounds 3`). judge.py does not run a scene past the cap and lists
it as capped. More rounds only after the user says yes, because every round is one more LLM call per
scene; then pass the new cap.

### 6. Report

```
video-studio-judge: OK | OK gates only | FAIL <reason> | PLAN <n> calls, waiting for approval
gates: G0 <st> G2 <st> G3 <st> G6 <st> G7 <st (scenes)> G8 <st (seams) | none declared>   lint <PASS|FAIL (rules | did not run)>   loudness <I> LUFS, peak <TP> dBTP
judge: <backend>, <absolute|target>   calls <n>
film r<N> <total>/10 (system <a>, arc <b>, frame <c>, distinct <d>)   versus <older file | round N-1>: <better|same|worse|none>   <k> gaps | skipped
<scene> r<N> <total>/10 <status> -> <engine worker> (<k> gaps)
...
render: <caller's file, no render made | draft (full) | draft span <ids>>   waived <n>
files: review/gates.json review/look/ review/lint.json review/<scene>-r<N>.json review/film-r<N>.json review/film/ review/verdict.md
```

`FAIL` carries the failing command's last error line.

## Error recovery

| Symptom | Fix |
|---|---|
| `ffmpeg has no drawtext filter` warning | Harmless: sheets have no timecodes. A Homebrew ffmpeg with freetype adds them |
| lint `hf preview did not answer` | Another preview holds the port: pass `--port <free port>`. Never `hf preview --kill-all`: it also stops the user's own Studio sessions for other videos |
| lint reads `duration 10 s` or finds nothing | The runtime never got ready: run `hf check --json` on the project and fix its errors |
| judge `claude printed no JSON` | `claude` not logged in, or a hook printed to stdout: run the command by hand from `$V` |
| judge `codex wrote no final message` | `codex login`; check `codex exec --help` still has `--output-schema` and `-o` |
| A verdict names a frame from the wrong scene | The render does not match `storyboard.json` times: re-render, or fix the storyboard, then re-judge |
| Same scene stuck at `ask` | That is the stop: the user decides; do not raise the cap on your own |
