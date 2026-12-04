# Footage: takes, segments, cuts and camera

Stages 7 and 8 for every scene that shows the real app. Read this before stage 7. Most of the rules here
exist because a real run lost time or shipped a visible fault without them; each says which.

## Contents

- Reuse a take before making one
- What the record worker needs
- Segments
- Cuts
- Camera

## Reuse a take before making one

Look for a take before making one: `videos/*/recordings/<lang>/` of this project may already hold the
same flow. Reuse it (copy the `.mov`, `.mp4`, json and sheets) when the app has not changed on those
screens since (`git log -1 --format=%cI -- <app source>` is older than the take) and the data on screen
(names, counts, the penalty, the result) is what this story needs; a story that needs other data gets a
new take. Say in the report which takes were reused.


## What the record worker needs

Per language: **Skill** `toolkit:video-studio-record` with the flow list, what each must show, the
language's locale, and `recordings/<lang>/` as output. Give it the exact on-screen data the story needs
(names, options, the result that must show), so its setup check can catch a wrong value before the long
take. A platform the video shows only as a still (a small phone on an end card) gets
`still only` in the worker call, not a take: two Android takes used as one still each cost 24 and 52 minutes. For a mobile app, say which moments show a
moving screen (game, physics, looping effect): the worker records those again as a slow take, which
needs a debug-only time-scale argument in the app and the user's yes before it is added. Give each
moment's on-screen length in the video too: the slow take must hold it for that length times the
segment's real-time speed, times 3. Languages after the first reuse the same flow
files with the locale changed. Web flows whose scenes get a camera record with `"deviceScaleFactor": 2`,
so zooms past 1.5x stay sharp; a flow that plays full frame or shows fast motion (a 2x take has about
13 distinct frames a second) keeps the default 1.


## Segments

Then fill each footage scene's `segments.<lang>` in `storyboard.json` (`in`, `out`, `speed`): web flows
from the step times in `recordings/<lang>/<flow>.json`, mobile takes from the moments the record report
lists. Recordings reused from an earlier video have no report: list the screen changes with
`hf measure cuts "$PWD/<mp4>"` (the mp4, not the `.mov`, whose timestamps it misreads), then look inside a
shot on a strip of one frame a second, where frame k is second k
(`ffmpeg -i <mp4> -vf "fps=1,scale=240:-2,tile=8x6" strip-%02d.png`),
and confirm each segment's first frame on the mp4 before cutting. A mobile scene of a moving screen (game, physics, looping effect) takes its segment from the
slow take, `"take": "<flow>.slow"`, at three times its real-time `speed` (3.0 for real time); input
and navigation scenes stay on the real-time take. Each take plays the app's random draws again, so a
loser's name or a ranking can differ between the takes; check that adjacent scenes agree. When they
do not, crop or time the real-time scene so the conflicting detail stays off screen (a ranking row,
a count), and re-take both only when no crop works. Choose them so `(out - in) / speed` equals the approved duration. When the footage cannot fill
it, change that scene's duration, recompute `start` and `total`, and tell the user every scene whose
duration changed. With music on, re-run `music.md` steps 4 and 5 (snapping again is safe); if `total` grew past the bed's
length, re-run its step 3 from the `ffmpeg -ss` line first.

A scene that follows a Blender hero shot starts its segment `in` where the hero scene's segment ends,
in every language, so the screen content does not jump at the match-cut. Give the hero scene a
segment per language too; otherwise the English version shows the Korean UI on the phone.


## Cuts

Footage cuts first, per language, for `recording` scenes and for `blender` mockup screens:
`python3 <skill>/scripts/footage_cut.py recordings/<lang>/<take, else flow>.mp4 --in <in> --out <out> --speed <speed>
--fps <storyboard fps> -o clips/<id>-rec.<lang>.mp4`. On busy screens (games, Canvas, physics) the
simulator recorder delivers frames in bursts after 0.1-0.3 s gaps, and a plain `fps=` resample throws
the bursts away, so the clip holds and jumps several times a second. The script reads the original
`<flow>.mov` and spaces its real frames evenly instead. A slow take (its json has `time_scale`) keeps
its real frame times, since even spacing would bend its clock. Never fill the gaps with `minterpolate`, which
smears text into ghosts. Its JSON line must show `stalls` of 0 or 1. The detector also counts the app's own short holds (an
overlay appearing, a judge pause, a slam starting), so for a scene above 1 look at the frames around
each hold: report it only when the hold is not in the app. Compare the clip's first frame with the mp4 at `in`;
a mismatch means the segment was picked from the wrong place. A montage (a list
of segments) cuts each piece to `clips/<id>-rec.<lang>.p<k>.mp4` the same way and joins them in order
with the concat demuxer (`ffmpeg -f concat -safe 0 -i <list.txt> -c copy clips/<id>-rec.<lang>.mp4`).

## Camera

Camera for every `recording` scene's cut (mockup screens need none; on a re-run, keep camera blocks
the user already approved): `node <skill>/scripts/camera_plan.cjs
--video clips/<id>-rec.<lang>.mp4 --out clips/<id>-rec.<lang> --emit-gsap "#cam-<id>"`, adding `--steps
recordings/<lang>/<flow>.json --in <in> --speed <speed>` for a single-segment web flow. Taps and focus
boxes go in a clip-time file you write, `clips/<id>-rec.<lang>.taps.json`, passed with `--taps`: take
times shift to `(t - in) / speed`, dropping ones outside the clip; in a montage, piece `k` adds the
lengths of the pieces before it. A web montage converts its steps into that file the same way (each
step's box centre as `x`, `y` and its size as `w`, `h`) instead of passing `--steps`. Mobile taps come
from `recordings/<lang>/<flow>.taps.json` when the record worker wrote one;
without taps it zooms on the region that changes first and longest. Apps whose whole screen animates
(confetti, backgrounds) give it nothing small to zoom on, and a tap point is often not what the viewer
should read (the chip that appears, not the button pressed). When you want a zoom, add a focus box to
the clip's taps file: an entry with `w` and `h` frames that region (centred on `x`, `y`) at time `t`. Check
the result with `--preview <mp4>`. Portrait phone UI is full-width: `--max-zoom 1.3` crops less. A web
take whose json has `"deviceScaleFactor": 2` takes `--max-zoom 2`; a 1x take keeps the default 1.5,
past which its text goes soft. It
writes zoom keys plus a GSAP function that applies them. When a
segment is mostly waiting, cut a wider segment and add `--retime 3` to compress the idle stretches
instead of raising `speed` for the whole scene; then use the `.retimed.` files. The retimed clip's
length is printed (`retimed_duration`): move `out` and re-run until it equals the scene duration
within a frame.
