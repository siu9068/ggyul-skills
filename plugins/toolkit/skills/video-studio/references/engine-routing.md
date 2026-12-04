# Engine routing

HyperFrames is the compositor and the default engine. Every other engine renders a clip that
HyperFrames places as media, so choose another engine only when it does something HyperFrames cannot
do as well. Fewer engines in one video means fewer installs, fewer renders and one consistent look.

| Scene needs | Engine | Why not HyperFrames |
|---|---|---|
| Titles, kinetic type, feature cards, charts, captions, transitions, UI mock built from scratch, maps | `hyperframes` | It is HyperFrames' home ground; check `hyperframes-registry` before hand-building any named effect |
| A hand-made or material look (ink, paint, print, film), a shader or simulation background, expressive or Hangul type, annotation, impact, time effects | `hyperframes` with a `technique` from `toolkit:video-studio-motion` | It is still a HyperFrames scene; the motion skill supplies how the effect is built and keeps it seekable |
| The real app in use | `recording`, composited in HyperFrames | Real footage is the proof. HyperFrames adds the cursor, zooms and callouts on top |
| A 3D wordmark or title | `blender` | Real lighting, reflections and perspective; CSS 3D looks flat next to it. The worker has scripts for a title and a device mockup only: any other object is a hand-written shot with first-guess values, so route it to `three` unless the user asked for Blender |
| The recording inside a phone or laptop in 3D space | `blender`, for the one hero shot ("One 3D shot" below) | HyperFrames' launch guide prefers product UI shown flat and readable; a tilted device trades legibility for spectacle, so it is one hero shot, never a scene where the viewer must read the UI |
| How a mechanism works, drawn as a precise machine that embodies the idea (a cache as a pin-tumbler lock), isometric technical illustration with a part tour | `isometric` | `toolkit:video-studio-isometric` builds and renders it frame by frame; HyperFrames has no part kit or painter ordering for this. Not for people, maps or charts |
| A subject in 3D space that the viewer must understand (an orrery, a cell, a heap, a city diorama, refraction), lit with a named look | `three` | `toolkit:video-studio-3dscene` has topic recipes, procedural kits and look profiles; it still writes a seekable HyperFrames scene. A 3D wordmark stays `blender`; a named effect or shader look stays `hyperframes` with a `technique` |
| Real-world footage or stills of something that cannot be recorded or drawn honestly (space, nature, history, places) | `stock` | `toolkit:video-studio-stock` finds openly licensed media and credits it; drawing a real place or event would invent it |

Default to `hyperframes` when two rows fit, with one exception.

## One 3D shot

Every stored storyboard of the last ten videos had no `blender`, `three` or `isometric` scene, because
the default above always won. So a video of 20 s or more plans one 3D shot unless the user declines it,
and the storyboard table shows it like any other row:

- A project video that shows the app: one `blender` device hero. The phone or laptop turns in space with
  the recording on its screen, ends frontal, and its `seam` into the next recording scene is `match` on
  the handoff rectangle, so the 3D object becomes the flat app. Put it at the hook or just before the
  peak, and not in the slot the last ledger row used.
  A web app in a landscape video uses the laptop hero, which ends on the screen's normal and writes the
  same handoff file.
- A topic video whose subject has a shape in space or a mechanism: one `three` or `isometric` scene for
  that subject, at the beat that explains it.

One, because the second tilted device costs legibility and render minutes and adds nothing the first did
not show. Under 20 s, or when Blender cannot be installed, say so in the storyboard message and use the
`match` seam from a graphic scene instead.

The product's own screens are real pixels whenever a take exists. A graphic scene that shows the app
uses a still or a clip from the take (`composite.md` "Seams" extracts the first and last frame), not a
screen redrawn in HTML: a redrawn screen drifts from the app and cannot hand over to the footage. The
HTML mock is only the fallback the user chooses when a recording fails twice (gate 7).

A topic video should not be all `hyperframes` cards: when the
brief's Promise or Taste asks for variety, give the mechanism, the 3D subject and the real-world proof each
the engine above that shows it best, and let `video-studio-shotcraft` judge the mix.

Three rows touch 3D, and one question separates them. Is the 3D thing a look laid over the scene (a
shader ground, a tilt, a turntable flourish, particles)? That is `hyperframes` with a `technique`. Is it
the subject the viewer has to understand, seen from a moving camera (an orrery, a heap, a cell)? `three`.
Is it a mechanism whose parts and their order are the explanation, drawn as a machine with a part tour?
`isometric`. Algorithm steps and data structures are a subject to understand: `three`, or `hyperframes`
when flat boxes and arrows say it as well.

`remotion` and `manim` are not routed to on their own: no video has needed them and neither has a worker
or a judge path here. Use one only when the user names it for this video, and then give it a scene where
it does real work (Remotion: the project's own React components rendered with real props; Manim: formula
or geometry morphs with LaTeX) following the sections below.

## Remotion clip (only when the user named Remotion)

Only for scenes marked `remotion`. Work in `videos/<slug>/remotion/` so the app's own dependencies are
untouched; import components from the app with a relative path or a workspace alias.

1. Skill `remotion-create` scaffolds the project; follow `remotion-best-practices` while writing the
   composition. Composition size and fps match `storyboard.json`; duration matches the scene. Those
   skills say to open Remotion Studio first and not to render by default; here the deliverable is a
   rendered clip, so skip Studio and render. That is the one default this pipeline overrides.
2. Skill `remotion-render` renders it. Opaque: `npx remotion render <CompId> ../clips/<id>-<name>[-<ratio>][.<lang>].mp4`.
   With alpha: `npx remotion render <CompId> ../clips/<id>-<name>[-<ratio>][.<lang>].webm --codec=vp9 --image-format=png
   --pixel-format=yuva420p`.
3. Components that fetch data, use timers or read `window` size need fixed props and a fixed size, or
   they render differently each frame.

## Manim clip (only when the user named Manim)

Only for scenes marked `manim`, after `video-studio-setup` installed the Manim group.

1. Skill `manim-composer` plans just this scene (not the whole video): what morphs into what, in how
   many seconds.
2. Skill `manimce-best-practices` while writing `videos/<slug>/manim/<id>.py`. Use the brand colours
   from `brief.md` instead of Manim's defaults, and the brand or a Hangul font for `Text`.
3. Render: `manim -qh --fps 30 -r 1920,1080 manim/<id>.py <SceneClass>` for an opaque mp4, or add `-t`
   for a transparent `.mov` and convert it:
   `ffmpeg -i <mov> -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 20 clips/<id>-<name>.webm`.
4. Match the scene `duration`: adjust `run_time` and `self.wait()` rather than retiming in HyperFrames.

## Blender clip

Skill `toolkit:video-studio-blender`, passing the scene's `inputs`, `duration`, the storyboard `fps`
and `size`, and the output path `clips/<id>-<name>[-<ratio>][.<lang>].(mp4|webm)`. For a mockup, cut the scene's segment
(`in`, `out`, `speed`) from the recording at the storyboard fps first and pass that file as `--video`. Use `--transparent` when the scene layers the
3D object over a HyperFrames background.

## Quality bar for every clip

- Same fps and size as the storyboard; HyperFrames can resample but mismatches show as judder.
- Duration within one frame of the scene's `duration`.
- Brand colours and fonts from `brief.md` in every engine, so cuts between engines do not jump in look.

## Isometric, three and stock clips

- `isometric`: Skill `toolkit:video-studio-isometric` with the scene row, fps, size per ratio, brand,
  `timing.json` and the scene's `inputs.vo` for cue times, and `clips/<id>-iso[-<ratio>][.<lang>].(mp4|webm)` as output.
- `three`: Skill `toolkit:video-studio-3dscene` at stage 9 like a `technique` scene (it writes the scene's
  sub-composition), or at stage 8 as a clip when the scene must be layered or reused across ratios.
- `stock`: Skill `toolkit:video-studio-stock` with the scene intent, duration, fps and size per ratio. It
  asks before downloading, writes `clips/<id>-stock[-<ratio>].mp4` and `stock/credits.json`. Put
  `CREDITS.md` in the video description; a CC BY-SA pick carries share-alike terms the user must accept.
