# Language versions

One storyboard, one HyperFrames project, one render per language. The brief's `Languages` lists them,
primary first (for example `ko (primary), en, ja`). Everything that changes with the language is a
composition variable, so a language version is a variables file plus a render, not a second edit.

## What varies, and where it lives

| Item | Primary | Each other language |
|---|---|---|
| Script | `script.md` | `script.<lang>.md`: adapted, not word-for-word. Same beat ids and scene split; shorter is fine, longer is not |
| On-screen copy | `hf/variables/<primary>.json` | `hf/variables/<lang>.json`, same keys |
| Claims | `claims.json` `text.<primary>` | `text.<lang>` on the same claim |
| Narration | `narration/<primary>/` | `narration/<lang>/beats.json` with the same ids |
| App footage | `recordings/<primary>/<flow>.mp4` | `recordings/<lang>/<flow>.mp4`, the same flow recorded with that locale |
| Clips cut from footage | `clips/<id>-rec.<primary>.mp4` | `clips/<id>-rec.<lang>.mp4` |
| Output | `out/<slug>-<primary>.mp4` | `out/<slug>-<lang>.mp4` |

Footage is re-recorded per language because the product's own UI in the viewer's language is what
makes the version feel native; subtitles over a Korean UI do not. Web flows take `"locale"` in the
flow file; iOS takes `-AppleLanguages (<lang>) -AppleLocale <locale>` (the record worker says where).
If a flow cannot run in a language (no translation in the app), keep the primary footage for that
scene and say so in the report.

## Narration in the user's voice

The cloned voice is the same `DEEPINFRA_TTS_VOICE` for every language: Qwen3-TTS speaks ten
languages including Korean, English and Japanese from one clone. Before synthesizing a whole language,
synthesize one beat of it into a separate directory (`narration/<lang>-probe/` with a one-beat
`beats.json`, so the real `timing.json` is untouched) and check its duration the way the narrate
worker describes. If the
accent or pacing is off for that language, ask the user whether to ship that version with captions only.

## Timing across languages

Scene durations are shared. With narration on, a scene's duration is the longest of its beats across
all languages plus air; shorter languages get more pause, which reads better than per-language cuts.
Footage segments (`in`, `out`) differ per language because each locale's take has its own timing:
store them per language, `"segments": {"ko": {"in": 20.0, "out": 41.0, "speed": 3.5}, "en": {...}}`,
each fitted to the shared duration.

## Composition rules

- Every visible string is a variable bound with `data-var-text`; every language-dependent media file
  (footage clip, narration wav, a text-bearing Blender or Remotion clip) is bound with `data-var-src`
  and keeps a real fallback `src`. A value that changes per language but is never shown as text (a
  colour that matches that take's loser, a scale that fits a longer name) goes under a top-level
  `"style"` object in the same file, which `claims.py` does not scan.
- Fonts per script: load a Hangul font for `ko`, a Japanese font for `ja`; a variable can switch the
  font family through `var(--font)`.
- Text boxes are sized for the longest language. Fit text with
  `window.__hyperframes.fitTextFontSize(text, { fontFamily, fontWeight, maxWidth })` (HyperFrames
  `references/runtimes.md`) rather than per-language CSS.
- Sub-compositions do not see render-time values through `getVariables()`; bind with `data-var-text`,
  `data-var-src`, and for script logic read a hidden `<span data-var-text="lang">`.
- Remotion clips with brand fonts need `@remotion/fonts` at the same version as `remotion`.
- Render each language: `hf render --variables "$(cat variables/<lang>.json)" --strict-variables
  --quality delivery --fps <storyboard fps> --output ../out/<slug>-<lang>.mp4`.
