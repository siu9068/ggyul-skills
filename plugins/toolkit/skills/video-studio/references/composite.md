# Composite: what the hyperframes skill cannot infer

Stage 9 and the review half of stage 10. The `hyperframes` skill knows how to build and check a
composition; this file holds what only this pipeline knows: how its clips, cameras, captions and audio
plug in, and the faults earlier videos shipped when a rule here was missing.

## Contents

- Variables per language
- Recording scenes: camera, highlights, cursor and taps
- Seams: into footage, out of it, and between scenes
- Captions
- Audio
- Grade, brand and clips from other engines
- House craft guides and the seam gate
- Cleanup after check and render
- Review frames
- Delivery renders

## Variables per language

Every language-dependent string and media file is a composition variable, with one
`hf/variables/<lang>.json` per language (`localize.md`), even for a single language: write it before the
first `hf check`, with at least `{"lang": "<lang>"}` plus the strings, because stage 10 and the judge
render with `--variables variables/<lang>.json`, which fails on a missing file. Bind them with
`data-var-text` and `data-var-src`: sub-compositions do not see values passed at render time through
`window.__hyperframes.getVariables()`. Script logic that needs the language reads a hidden
`<span data-var-text="lang">`.

## Recording scenes: camera, highlights, cursor and taps

Recording scenes: wrap the `<video>` in a `<div id="cam-<id>">` that fills a parent with
`overflow: hidden`, and move the wrapper, never the timed media element. Inline every language's
`<clip>.gsap.js` (each registers itself as `window.__vsCamera["<id>-rec.<lang>"]` without globals)
and call the current language's one on the scene timeline: `window.__vsCamera[key](tl, "#cam-<id>")`,
where `key` is `<id>-rec.<lang>` (or `<id>-rec.<lang>.retimed` for a retimed clip).
The camera plan is the only camera on a recording: a motion scene that frames the recording never adds
its own zoom or pan keys on top (no push-in, no zoom in and back out). One zoom per scene at most,
inside the take's cap (1.3x on portrait phone UI, 1.5x on a 1x web take, 2x on a 2x web take: past the cap
text goes soft or the phone leaves the frame), and none at all when the scene's message reads at full frame.
Highlights on a recording (circle, underline, box, arrow): one per scene, on the element that carries
the scene's message. Place it from the element's measured box, never by eye: the taps file's or step's
`x, y, w, h`, or the element's pixel box measured on the clip frame at that time (crop the frame and
check). Map it through the same camera transform so it moves with the zoom, draw it only after the
camera has landed, and give it an end: fully gone 0.3 s before the scene ends, so nothing stays during
or after the transition. Check each highlight on a frame at its middle time: the mark must sit on the
element; move it until it does.
Web flows also get an oversized cursor from `recordings/<lang>/<flow>.json` steps, shifted into clip
time as `(t - in) / speed`. Mobile flows get a tap ripple and a soft tap sound at the taps file's
times (not at camera events, which are mostly whole-screen changes).

## Seams: into footage, out of it, and between scenes

Every scene after the first carries a `seam` in `storyboard.json` (`handoff.md`), chosen at stage 5. A
storyboard written before this rule has none: give every cut one before building. This section is how
each kind is built. It exists because of what shipped without it: in the last four app
videos every cut between a graphic or stock scene and the phone was a band of the look's material
sweeping over a plain hard cut. The band covered a third of the frame or less on the cut frame, so above
and below it the new scene was already there, and the phone appeared whole in one frame. In one video
half the band vanished at the cut, because each scene drew its own half.

What the scenes share is the kit's (`video-studio-motion` kit mode): the ground, the device frame with
its rectangle per ratio, corner radius and shadow, and the cover. A scene places them and never restyles
them, so both sides of a cut draw the same pixels.

`match`: the carrier sits at the same rectangle on both sides and only what the cut is about changes.

- Graphics into footage. The motion scene brings the carrier in with its own move (the device rises,
  unfolds or draws on; a card grows into the screen) and it is at rest on the next scene's opening
  rectangle for at least the last 0.2 s. Inside it sits the footage's first frame as a still:
  `ffmpeg -i clips/<id>-rec.<lang>.mp4 -frames:v 1 hf/assets/clips/<id>-rec.<lang>.first.png`, one per
  language. The recording scene opens on the same rectangle with the camera plan's first key, so at the
  cut nothing changes except that the screen starts to play.
- Footage into graphics. The next scene opens on the footage's last frame as a still
  (`ffmpeg -sseof -0.1 -i <clip> -update 1 hf/assets/clips/<id>-rec.<lang>.last.png`) in the same
  rectangle, with the wrapper at the camera plan's last key (`.camera.json`), then turns it into its own
  layout: the screen shrinks into a card slot, tilts away, is written over.
- Footage to footage. The device does not move or restyle; the cut is the screen changing. Keep the
  caption plate in place too when both scenes have one.
- Graphics into a Blender device shot. Render the shot `--transparent` and lay it over the kit's ground,
  the same ground the graphic scene ends on; the ground is the carrier and the device enters by its own
  turn, already moving on its first frame.
- After a Blender hero shot (phone or laptop): the rectangle and corner radius come from the hero clip's handoff file (its
  full file name plus `.handoff.json`, as in `s02-phone.ko.webm.handoff.json`), and the flat recording
  starts exactly there, then grows to its layout, or stays when the hero already ends on it. The viewer sees the 3D phone become the app. The
  rectangle is in the clip's own pixels: if you move or scale the clip in HyperFrames, apply the same
  offset and scale to it. Keep a thin dark border and the device corner radius on the flat frame for the
  first few frames, so the metal frame does not vanish in a single frame.
- A still takes the same grade as its clip (`polish.md` applies the payload to footage `<img>` too). An
  ungraded still beside a graded video turns the cut into a tone jump.
- In a 16:9 project, declare every `match` in motion-doctrine's seam ledger as `type: match-cut` with a
  DOM carrier on both sides (`"carrier": {"out": "#s02-device", "in": "#s03-device"}`; for a hero clip,
  a transparent proxy div at the handoff rectangle). The gate allows 12 px of centre and 5 % of size
  across the cut. It reads 1920x1080 only: in other ratios the frame pair below and G8 are the check.

`cover`: for a change of world, where nothing can carry (a full-bleed stock shot and the phone, a chapter
change). The look's transition material hides the cut. It is one element in the root composition
(`index.html`), above every scene on its own track, drawn by one function of root time: a scene is
switched off at its end, so a cover drawn half in each scene loses a half. On the cut frame and the frame
before it the material covers every pixel; size it from its speed (a band moving 500 px a frame needs
its solid part wider than the frame plus that travel). The material is textured, not one flat colour: more than three flat frames fail gate G2. One cover per
video, the kit's.

`curve`: both sides move along the same axis at the same speed and the cut falls mid-move
(`cut-the-curve`, below). For two graphic scenes. `hard`: a still cut on a bar, for the hook or a
punchline.

In every kind, nothing appears or disappears whole in one frame at a cut: a device, card or caption plate
that is on one side only arrives before the cut or enters with its own move after it. The same holds
inside a scene, when footage gives way to a drawn screen.

Check each seam before the full render: `hf snapshot --at <cut - 1 frame>,<cut>` and read the pair. A
`match` pair differs only inside the carrier; a `cover` pair shows no pixel of either scene. On the
render, `look.py` gate G8 measures the same thing (`video-studio-judge`): a `match` or `cover` seam whose
two frames do not correlate fails.

## Captions

Narration on: captions from `narration/<lang>/timing.json` text, timed with `hf transcribe` on the wavs
when word timing is wanted. Read `captions-overlay` (House craft guides, below).

Any burned-in caption or subtitle line: the fill is white or near-white
(`#FFFFFF` to `#F2F2F2`) on a dark backing, or near-black on a light plate. The backing is either a
plate behind the line (`rgba(0,0,0,.6)` or darker, padding about 0.3em by 0.6em) or a dark stroke of 2 to
3 px plus a soft dark shadow. Use the plate when the ground under the caption is busy footage or changes
between light and dark scenes. Never a neon or highly saturated fill (lime, cyan, hot pink, fluorescent
yellow) for caption text, and never a stroke or glow lighter than the fill or the same lightness as it
(a white outline on fluorescent text blurs into bright frames). The fill reaches a 4.5:1 contrast ratio
against the plate or stroke colour. An emphasis word may take the brand accent only when that colour
also reaches 4.5:1 against the same backing; otherwise emphasise with weight or scale, or a highlighter
bar behind dark text.

## Audio

- Music: `hf/assets/bgm/track.wav` and the beat grid `hf/assets/bgm/grid.json` from stage 6. Land accents
  (a word slam, a card arrival, a camera push) on the grid's `bar` beats first, not only the cuts. Duck
  music under narration (`polish.md`).
- Sound effects: the `sfx` cues shotcraft wrote into `storyboard.json`. Copy `sfx/` into each project's
  `assets/sfx/` (media a composition plays must sit under `assets/`) and place each scene's cues at scene start
  plus `t`. A storyboard with no `sfx` cues gets none: the user declined them at stage 5.
- Narration: audio elements are `id="vo-<beat id>"`, which `srt.py` reads, placed at scene start plus the
  scene's `inputs.vo` offset, the times the stage 8 clips were timed to.
- Every narration and sound-effect `<audio>` carries `data-duration`, its file length from `ffprobe -v
error -show_entries format=duration -of csv=p=0 <file>`: without it each one runs to the end of the
video and `hf check` reports `duplicate_audio_track`. Effects that overlap in time go on separate
`data-track-index` values.

## Grade, brand and clips from other engines

- One grade on every footage and engine clip, from `hf/grade.json`, as `polish.md` says; it is what
  makes a screen recording and a Blender render cut together.
- Brand colours, fonts and logo from the brief; a font per script when languages differ.
- Clips from other engines enter as media; **Skill** `hyperframes:remotion-to-hyperframes` covers the
  media level when a placement question comes up.

## House craft guides and the seam gate

HyperFrames ships house craft guides that are not exposed as skills, in
`<PLUGIN_ROOT>/.agents/skills/<name>/SKILL.md`. Read `motion-doctrine` always, `oversized-cursor` for
web recording scenes, `captions-overlay` when captions are on, `cut-the-curve` for transitions. Missing
ones are skipped, not fatal. Skip `seam-craft`: it describes an injector and `assemble-index.mjs`
overlap that this flow does not use, and contradicts motion-doctrine's zero-overlap seams.
motion-doctrine's seam gate (`seam-gate.mjs verify`) applies to its moving seams (`cut`, `match-cut`). A
still hard cut on the beat has no exit or entry vector, so leave it out of the ledger and check it on
the contact sheet. Any seam fails `zero-overlap` while the outgoing scene stays at opacity 1 after
its end: set that scene's root to opacity 0 at its end time. The gate reads 1920x1080 only, so other ratios are checked on the
contact sheet. If the gate fails at once with
`preview server exited early`, pass
`--server-cmd "node <PLUGIN_ROOT>/skills/hyperframes/scripts/plugin-cli.mjs preview --foreground --no-open --port {port}"`.

## Cleanup after check and render

`hf check` and renders leave a warm-check server and headless Chrome behind. When done, stop only the
Chrome and node processes with files open under the folder; a plain `lsof | xargs kill` also kills the
shell running it when that shell's cwd is inside (exit 144). `<dir>` is the absolute path of
`videos/<slug>`:

```bash
lsof -t +D <dir> | grep -vxE "$$|$PPID" | paste -sd, - | xargs -I{} ps -o pid=,comm= -p {} \
  | awk '/[Cc]hrom|node/ {print $1}' | xargs kill
```

## Review frames

`hf snapshot --review --json` in the primary project captures every scene at its start plus 0.3 s and its
middle, a five-frame strip around every cut and the same frames at phone width, and prints where it put
them (`review-beats.jpg`, `review-seam-NN.jpg`, `review-phone.jpg`). Read all three kinds, for the primary
language and ratio first, and fix every frame that is empty, cut off at the edge or unreadable before
the user sees it. Footage counts as cut off when a frame with the camera at rest is missing the app's
top bar or bottom buttons that the source clip shows: check every ratio. Captions: for each captioned
scene take one more snapshot (`hf snapshot --at <t>`) at the moment the ground under the caption is
brightest or busiest, crop the caption box at full size and read it. It fails when any syllable is hard
to read, the fill is neon or saturated, or the outline or glow is as light as the fill; fix the colours
by the Captions rule above and snapshot again.

`hf snapshot` has no variables flag, so review each extra language from its rendered mp4: one frame per
scene with `ffmpeg -ss <t> -i <mp4> -frames:v 1 <png>`, looking for text that overflows in a longer
language.

## Delivery renders

Render every language and ratio from inside its project:

```bash
hf render --variables variables/<lang>.json --strict-variables --quality delivery --fps <storyboard fps> \
  --output ../out/<slug>-<lang>[-<ratio>].mp4
python3 <skill>/scripts/loudness.py out/<slug>-<lang>[-<ratio>].mp4          # from videos/<slug>/
```

Pass `--fps` every time: without it the render takes the composition root's rate, which is 30 unless the
project set it. Never two renders at once. `loudness.py` brings each file to -14 LUFS with the true peak
at or under -1 dBTP by one plain gain, so every language and ratio of a video lands on the same level
(earlier videos went out between -11.6 and -15.7). A video with no sound is left alone (`"audio": false`). `"limited": true` means the peaks kept it under the
target: lower the loudest effect or the music in the project and render again, rather than forcing it.
