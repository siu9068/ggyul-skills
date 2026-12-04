# Sound effects

Condensed from video-shotcraft `references/sound-design.md` and `sfx-sourcing.md` (Apache-2.0).
video-studio's `polish.md` places the effects at stage 9; this worker plans them per scene at stage 5
and fetches the files, so the stage 9 mix starts from pinned cues.

## Where effects come from

1. The `hyperframes:media-use` bundled library first: offline, no credit needed. Files and keys are in
   `<PLUGIN_ROOT>/skills/media-use/audio/assets/sfx/manifest.json` (whoosh, whoosh-short, whoosh-cinematic,
   impact-bass-1, impact-bass-2, riser, sparkle, chime, pop, click, click-soft, key-press, typing, glitch-1
   to 3, ping, notification, error). `whoosh` and `whoosh-short` are the same file, as are `click` and
   `click-soft`. Copy what you use into `sfx/` (a local copy, no network).
2. Freesound for a specific foley the bundle lacks (paper slide, page turn, mechanical switch, camera
   shutter, glass, a particular impact): `scripts/sfx_source.py`, behind the confirmation gate in SKILL.md.

The user's own audio always wins.

## What to pick

Vocabulary for a product or explainer video: whoosh for camera moves, impact for a landing, riser for a
build-up, sparkle for a light accent, a transition sound for a cut, and real foley for any action the
picture shows (S4: typing gets keys, items dropping in get a pop each). No game-like synth plucks,
bloops or cartoon bounces (S1). A click is fine when it sounds like a real object (a shutter, a switch);
`confirmation tone`, `bleep`, `notification` are synthetic UI feedback and only fit when the scene is about
a system alert.

Write each cue as a need before searching: scene, action, material or source, length, attack and tail,
licence. Example: paper card slides in, `dry paper slide`, 0.2 to 0.8 s, single action, no long tail, CC0.

| Picture | Query | Look for |
|---|---|---|
| Card flies in, camera move | `short soft whoosh` | Where the attack peaks, no long tail |
| Paper slides, page turns | `dry paper slide`, `single page turn` | Real paper, one action |
| Switch, light tap | `mechanical switch click` | Short and physical, not a UI tone |
| Wordmark lands | `short cinematic impact` | Weight without low end that buries the music |
| Typing | `computer keyboard typing` | Rhythm density, length, noise floor |
| Assembly and afterglow | `cinematic riser`, `subtle shimmer` | The rise reaches the landing; natural tail |

Ranking evidence: match to the source first, then length, the uploader's description, downloads and
rating (a 4.4 from many raters beats a 4.9 from six). The tool measures; it does not listen. Write "not
auditioned" in the report unless someone listened in context.

## Licences

Default CC0. `--license by` also allows CC BY, whose credit must reach the published video's description or
end credits, not only the project files. Never BY-NC, Sampling+ or unknown. `get` re-reads the sound's page
and checks the real licence before downloading. Files are Freesound's high-quality MP3 previews, not the
uploader's originals; never label them lossless.

## Commands (run from videos/<slug>/)

```bash
S=<skill>/scripts/sfx_source.py
python3 $S search "dry paper slide" --max-duration 1 --limit 5 --output sfx/search-paper.json
python3 $S get fs:12345 fs:67890                 # into sfx/, manifest sfx/credits.json, sfx/CREDITS.md
python3 $S analyze sfx/riser.mp3                 # any file: duration, sample peak, 10 ms RMS peak time
```

`get` writes `sfx/fs-<id>.mp3`, adds a row to `sfx/credits.json` (source page, author, licence URL, preview
flag, SHA-256, download time, `analysis`) and regenerates `sfx/CREDITS.md`. It refuses to overwrite a file
it did not write or that was edited since, runs one at a time per folder (lock file), and on a partial
failure keeps the successes and exits 1: retry only the failed ids. A site error, rate limit or changed page
stops Freesound for this run; say so and fall back to the bundle. After trimming or normalising a file, run
`analyze` again and add a line to that row's `changes`.

## Cues in storyboard.json

```json
"sfx": [{"t": 0.42, "file": "sfx/fs-470189.mp3"}, {"t": 2.86, "file": "sfx/impact-bass-1.mp3"}]
```

`t` is seconds from the scene's start at which the file starts playing, already moved earlier by the file's
own peak: `t = action time - analysis.energy_peak_seconds`.

The action time is scene-local. For an action the picture shows on its own, take it from the scene's beats
or the shot card's timing table. For an action the narration names, anchor it to the word:

```
action time = inputs.vo[<beat id>] + <word start in that beat's wav>
```

`inputs.vo` is on every narrated scene (`"inputs": {"vo": {"b03": 0.4, "b04": 4.62}}`), the same offsets
the `vo-<beat id>` audio gets in HyperFrames. The word start comes from `narration/<lang>/words.json`
(`beats.<id>.words` as `[text, start, end]`, video-studio-motion `references/review-and-sync.md` section 1)
when its `sig` matches `timing.json`; without it, spread the beat's `duration` evenly over its characters
and say which cues use that estimate. Only a narrated scene with no `inputs.vo` falls back to the first beat
at 0.4 s and the rest back to back by `duration`; the report names those scenes. Example: with `inputs.vo.b05` at
9.16, a word starting 1.42 s into b05.wav and a whoosh that peaks at 0.18 s, `t = 9.16 + 1.42 - 0.18 = 10.40`. Scene-local times follow the scene when
beat_snap.py moves cuts. `file` is relative to `videos/<slug>/`; stage 9 copies `sfx/` into each HyperFrames
project's `assets/sfx/`.

Placement rules:

- At most about one effect per second outside a tap run, and none on a beat the music already accents (S2,
  polish.md). With music on, pin only actions the picture alone has; leave the beat to the drums.
- Rapid repeats of one action: alternate two different samples (check `sha256` so the pair is not one file
  twice), step the volume down along the run (0.40 to 0.25 in six steps upstream), and let the spacing follow
  the animation's acceleration. When it gets too dense to hear each hit, fade it into one swoosh.
- Riser, impact, sparkle is the closing sentence: riser under the build-up, impact on the landing,
  sparkle on the afterglow. Use it where the storyboard has that shape, not on every ending.
- A long sample (over 5 s: typing, ambience, machinery) gets cut to the action's length; an impact keeps its
  natural tail.
- A quiet file (sample peak below -12 dBFS) gets swapped or pre-processed, not just turned up.
- Sound is pinned after picture lock. Any change to a scene's duration or order re-checks every cue in and
  after that scene (S3).
