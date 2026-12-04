# One look, one sound

Stage 9 finishing. Clips from three engines and a screen recorder meet in one timeline; without a
shared grade and a sound plan the cuts between engines show.

## Grade

One payload for the whole video, kept in `hf/grade.json` and applied to every `<video>` and footage
`<img>` in every ratio project. HyperFrames applies it in its own shader (`data-color-grading`), so the
clip files stay untouched and a change is one re-apply.

1. Pick the look from the brief's tone. Read `hyperframes:media-use` `references/media-treatments.md`,
   then try two or three presets on one frame of a recording scene and one of a Blender scene with
   `hf grade-compare`. The usual base for app promos is `clean-studio` or `soft-boost` at intensity
   0.3 to 0.5, plus `"details": {"grain": 0.05 to 0.1}`. Grain on every clip is what makes a flat screen
   recording and a rendered phone look shot on the same camera.
2. App UI carries brand colours: keep intensity at 0.5 or below and compare a brand-coloured element
   before and after. Never shift a brand hue to fit a look.
3. Apply, per composition file that has media:
   `hf media-treatment --project . --file compositions/<id>.html --selector video --grading "$(cat grade.json)" --apply --json`.
   The selector applies to every element it matches; add `--selector-index <n>` to treat one. A
   re-apply merges into the existing payload, so after removing a key from `grade.json` run `--clear`
   first. Repeat in `hf-9x16/` and any other ratio project, from the same `grade.json`.
   `hf grade-compare --grades` takes a file path, not inline JSON.
4. Check: a snapshot on both sides of every engine change (recording to Blender, Blender to recording).

## Sound design

Music sits at the bottom, effects above it, narration on top. The effects are the `sfx` cues
`toolkit:video-studio-shotcraft` wrote into `storyboard.json` at stage 5 (its `references/sfx.md` holds
the vocabulary, the bundled library and where each cue lands); stage 9 places them, it does not choose
them. A storyboard without cues gets no effects. Each effect is an `<audio>` in `hf/index.html` with
its own `data-start`, `data-duration` and `data-volume`.

- Hero settle time, for a cue on a Blender hero shot: the hero scene's `start` plus `settle_frame / fps`
  from the clip's `.handoff.json` (the move stops there and the last 0.5 s holds). Older handoff files
  without the key: `frame - 0.5 * fps`.
- Taps in a recording get a soft click at each tap, at 0.3 volume. In composite time that is the scene's
  `start` plus the clip-time `t` from `clips/<id>-rec.<lang>.taps.json`. Taps differ per language and a
  variable cannot move `data-start`. When the languages' taps are within 0.2 s of each other, place one
  set at the midpoint. Otherwise give each language its own set, each `<audio>` bound with
  `data-var-src` to the click or, in the other language, to a silent file in `assets/sfx/`.
- Fewer is better: one effect per second at most outside tap runs, and none on the beat the music
  already accents.
- Narration on: duck the music under the voice (`hyperframes:media-use` `references/mixing.md`) and
  keep effects 0.1 lower while a beat plays.
- Loudness is set on the finished file, not by ear: `scripts/loudness.py` at stage 10 brings every
  delivery render to -14 LUFS with the true peak at or under -1 dBTP. When it reports `"limited": true`
  an effect or the music peaks far above the mix: lower that element and render again. A MusicGen bed
  comes out near -19 LUFS with peaks far above its average, so raising its volume alone clips: put a
  `data-fx-chain` on the music element with gain first and a limiter at -1.5 dB after it (about +12 dB
  brought the dokbox bed to -14), render a draft, and measure again.
