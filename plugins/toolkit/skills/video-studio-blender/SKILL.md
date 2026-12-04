---
name: video-studio-blender
description: >-
  Renders 3D video shots with the Blender CLI headless: a phone or laptop mockup playing a screen recording, or an extruded 3D title.
  Builds and renders 3D clips for a product video from the command line (blender -b -P, Blender 5.x,
  EEVEE): a phone or laptop mockup whose screen plays the app recording with an orbit or push-in
  camera, an extruded 3D wordmark or title (Hangul through a system font) with a camera reveal, and
  custom bpy scenes built on the same helpers. Outputs h264 mp4, or VP9 webm with alpha for layering
  in HyperFrames. Use when the user asks for a Blender render, a 3D device mockup, a 3D logo or title,
  or 3D shots for a video: "녹화본을 아이폰 목업에 넣어서 3D로 돌려줘", "블렌더로 3D 로고 인트로 만들어줘",
  "노트북 목업 샷 렌더해줘", "render a 3D laptop mockup of this recording". A full video request goes
  through video-studio, which calls this per 3D scene. Not for modeling or editing .blend assets by
  hand, game assets, Three.js scenes (video-studio-3dscene), or 2D motion graphics (HyperFrames).
allowed-tools: Bash, Read, Write, Edit
---

# video-studio-blender

Blender runs headless here: a Python script builds the whole scene, renders, and exits. Nothing is
saved as `.blend` unless asked, so a shot is reproducible from its command line. Paths below are
relative to this SKILL.md's directory; clips go to `videos/<slug>/clips/` in the project (or the path
the caller gives).

`blender` must be on PATH (`toolkit:video-studio-setup` links it). The scripts target Blender 5.x
names: engine `BLENDER_EEVEE`, `image_settings.media_type`, layered actions.

## Shots

Common flags for both scripts: `--out` (`.mp4`, or `.webm` with `--transparent`), `--seconds` (4),
`--fps` (30), `--res` (1920x1080), `--bg` (#0b0b10), `--env` (#808080), `--transparent`, `--samples`
(64), `--margin` (1.35; larger makes the subject smaller in frame), `--preview` (one PNG at the midpoint
instead of the clip), `--frame <n>` (with `--preview`, render frame n instead). Colours render with the
Standard view transform so brand and UI colours stay exact. Motion blur is always on.

`--bg` is only what the camera sees behind the subject; `--transparent` drops it. `--env` is the world
colour for light and reflections, brighter above than below like a studio. Keep it neutral grey so the
subject looks the same on any background. A saturated `--env` tints every reflective surface.

Device mockup, the recording plays on the screen:

```bash
blender -b --factory-startup -P scripts/device_mockup.py -- \
  --video recordings/signup.mp4 --device phone --seconds 4 --fps 30 \
  --out clips/s03-phone.webm --transparent
```

- `--device phone|laptop`; the screen takes the recording's aspect ratio. The phone is a generic slab at
  real scale (71.5 mm wide, 8.3 mm thick): metal frame, black glass front, frosted back in `--body`,
  side buttons, a camera module on the back. The screen has rounded corners inside a thin black border
  and almost no gloss, so the recording keeps its colours.
- `--move hero|orbit|push|static` (hero). Hero on the phone: it starts turned about 36 degrees
  with some tilt, swings to frontal with one small overshoot while the camera eases in, and holds
  perfectly frontal for the last 0.5 s. `--end-fill` (0.8) is the screen height over the frame height
  at the end. Hero on the laptop: the laptop stays put and the camera swings in from 30 degrees to the
  side and a little above, ending on the screen's normal, so the tilted lid reads as a flat rectangle for
  the last 0.5 s; the keyboard runs off the bottom of the frame. The orbit sweeps from -28 to 22 degrees, so the
  midpoint is close to frontal. Position and scale in the final frame are HyperFrames' job: render the
  device centred and place the clip there.
- A soft shadow falls on a catcher behind the phone (under the laptop). It is part of the alpha, so a
  `--transparent` clip carries it onto whatever background HyperFrames puts under it.
- `--dof [f-stop]` turns on depth of field focused on the screen, f/4 when no value is given. The
  frontal end frame stays sharp; the turned start goes slightly soft at the far edge.
- `--video-start <s>` starts the screen that many seconds into the recording.
- `--body <hex>` for the device colour. The frame metal is a lighter mix of it.
- The screen frame advances one recording frame per scene frame, so the `--video` fps must equal
  `--fps`. video-studio passes a segment already cut at the storyboard fps (`clips/<id>-rec.<lang>.mp4`). Given
  a whole 60 fps take instead, cut the segment first with
  `python3 <video-studio>/scripts/footage_cut.py rec.mp4 --in <in> --out <out> --speed <speed> --fps <--fps>
  -o clips/<id>-rec.<lang>.mp4`; a plain `fps=` resample of a simulator take holds and jumps.

The hero move also writes `<out>.handoff.json` (next to the clip, or the preview PNG):

```json
{"x": 761.13, "y": 108.0, "w": 397.75, "h": 864.0, "corner_radius_px": 52.34, "frame": 120}
```

It is the screen rectangle on the last frame in output pixels, top-left origin, from projecting the
screen's corners through the camera. `frame` is the last scene frame, 1-based, so it is video frame
`frame - 1`. The last 0.5 s all have this rectangle. To match-cut into the flat recording, place the
recording at exactly this rectangle with this corner radius as the first frame of the next scene, then
grow it to its layout. If the compositor moves or scales this clip, the rectangle moves with it.

3D title:

```bash
blender -b --factory-startup -P scripts/title_3d.py -- \
  --text "귤 스튜디오" --font /System/Library/Fonts/AppleSDGothicNeo.ttc --move reveal \
  --color "#e8e8ee" --accent "#4c7dff" --out clips/s01-title.webm --transparent
```

Blender's built-in font has no Hangul, so pass `--font` for any Korean text. Prefer the project's
brand font file when it has one. A bright brand colour reads as olive on metal; add `--glow 0.35` (0.3
to 0.5) or lower `--metallic` to keep it bright.

Custom shot: write a new script next to the output (`clips/<scene>.py`) that does
`sys.path.insert(0, "<this skill>/scripts")` and imports `common` for `parse`, `reset_scene`,
`material`, `three_point`, `shadow_catcher`, `camera`, `fit_distance`, `key_path`, `orbit`, `render`. Keep the same flags
so the render step is identical.
Lighting rigs, lens and move choices, material values, grades and toon looks for custom shots: [references/look-recipes.md](references/look-recipes.md).

## Workflow per shot

1. Preview first: run with `--preview --samples 16` and look at the PNG. For hero, also preview
   `--frame 1` and the last frame. Check framing (subject not
   cropped, not tiny), that the screen shows the recording the right way up, and contrast against the
   background. Adjust and re-preview; a full render is minutes (twice as long at 60 fps), a preview is seconds.
2. Render the clip at full samples.
3. Verify with `ffprobe`: codec h264 (or vp9 with `alpha_mode=1` for `.webm`), the requested size, and
   duration within one frame of `--seconds`.

## Output

Each clip in `clips/`. When called from video-studio, report the clip's manifest row and let the
orchestrator write `clips/manifest.json`:

```json
{"id": "s03", "engine": "blender", "path": "clips/s03-phone.ko.mp4", "lang": "ko", "ratio": "16:9",
 "duration": 5.0, "fps": 30, "size": [1920, 1080], "alpha": false}
```

Report:

```
video-studio-blender: OK | FAIL
<id>: <path>  <duration> s  <codec>  alpha=<bool>
```

`FAIL` carries the Python traceback's last line and the command that produced it.

## Error recovery

| Symptom | Fix |
|---|---|
| `blender: command not found` | Run `toolkit:video-studio-setup` |
| Screen is black in the render | The `--video` path is wrong or not readable by Blender |
| `bpy: couldn't find 'scripts/modules'` | `blender` on PATH is a symlink; `toolkit:video-studio-setup` replaces it with a wrapper |
| Phone screen or frame tinted | `--env` is saturated; keep it neutral grey and put the colour in `--bg` or HyperFrames |
| Screen plays too fast or slow | `--fps` differs from the recording's fps (see above) |
| Tofu boxes instead of Hangul | `--font` missing or the font lacks Hangul |
| `AttributeError` on a render setting | Blender older than 5.0; the scripts need 5.x |
