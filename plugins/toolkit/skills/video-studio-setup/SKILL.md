---
name: video-studio-setup
description: >-
  Installs or updates the video-studio toolchain globally: HyperFrames, Remotion skills, Blender CLI, Playwright, Manim on demand.
  Checks this machine for everything the video-studio pipeline needs and installs or updates the
  missing pieces globally, at their latest versions: the HyperFrames plugin, the Remotion skills,
  technical-video-script, the Blender CLI on PATH (Blender.app already installed or brew cask),
  Playwright with Chromium for screen recordings, and Manim Community with its skills only when a
  video actually has a Manim scene. Reports DeepInfra narration env vars without ever writing a key.
  Use when the user asks to set up, install, update or check the video tools: "영상 툴 세팅해줘",
  "비디오 제작 도구 설치해줘", "블렌더 CLI 잡아줘", "hyperframes 최신으로 올려줘", "manim 깔아줘",
  "set up the video toolchain". A full video request goes through video-studio, which calls this
  first. Not for making a video, recording an app, rendering Blender shots or narration.
allowed-tools: Bash, Read
---

# video-studio-setup

The video-studio pipeline (`toolkit:video-studio`) chains HyperFrames, Remotion, Blender, Manim,
Playwright and DeepInfra TTS. This skill makes sure each one is present and current on this machine,
installing globally so every project can use them. Paths below are relative to this SKILL.md's directory.

## 1. Check

```bash
bash scripts/check.sh
```

It is read-only and prints one row per item: `<item> <ok|missing|old|broken> <detail>`. Treat `broken`
like `missing`. Decide what this run
needs from the caller's input:

- Core, always: node, ffmpeg, ffprobe, hyperframes-plugin, skill:technical-video-script.
- Engine groups, each only when the caller says a scene uses it: blender; remotion
  (skill:remotion-create, skill:remotion-render); web recording (playwright, playwright-chromium); iOS
  recording (xcode-simctl); Android recording (adb, from `brew install --cask android-platform-tools`, plus
  a booted emulator or a device the user provides: an emulator image is never installed here).
- Manim group (manim, skill:manim-composer, skill:manimce-best-practices): only when the caller says a
  scene uses Manim, or the user asked for Manim directly. Manim pulls cairo and pango, and MathTex
  needs a LaTeX install of several hundred MB, so it is not installed speculatively.
- Music group (yt-dlp): when the video has music. It downloads a free-use track from YouTube when the
  Audio Library in the user's browser has none. musicgen-venv joins it only when the caller says the
  music must be generated (no free track found, or the user asked for it): about 1 GB of torch and the
  MusicGen-small weights, so it is never installed speculatively.
- Deliver group (zbar): only when the brief asks for end cards with QR codes; it decodes them to check
  the link. Homebrew may upgrade shared libraries under ffmpeg while installing it: run `ffmpeg -version`
  after, and `brew upgrade ffmpeg` if it fails to load.
- Narration env vars: only reported. They matter only when the video has narration.

With no caller input (the user asked to set up the video tools), use every group except Manim and say
so.

## 2. Confirm before installing

Show the user the rows that are `missing` or `old` in the needed groups, with the exact command for
each from the table below, and wait for an explicit yes in this turn. Global installs change the
machine for every project, so a yes from an earlier request does not carry over. If everything needed
is `ok`, report the table and stop: there is nothing to confirm. One exception: when video-studio passes
`install approved (auto)`, the user approved installs for this video at its auto-mode start confirmation;
install without waiting and list every command you ran in the report.

## 3. Install or update

| Item | missing | old |
|---|---|---|
| node | Tell the user: install Node 22+ with their version manager, the latest LTS by default (`nvm install --lts`). Do not switch their default Node yourself. | same |
| ffmpeg, ffprobe | `brew install ffmpeg` | `brew upgrade ffmpeg` |
| hyperframes-plugin | `claude plugin marketplace add heygen-com/hyperframes` then `claude plugin install hyperframes@hyperframes` | `claude plugin marketplace update hyperframes` then `claude plugin update hyperframes@hyperframes` |
| skill:remotion-* | `npx -y skills add remotion-dev/skills -g -y` | `npx -y skills update -g -y` |
| skill:technical-video-script | `npx -y skills add samber/developer-relations-skills --skill technical-video-script -g -y` | same update as above |
| blender | App present: write a wrapper, not a symlink (Blender finds its Python modules from the real binary path, so a symlink crashes on `import bpy`): `printf '#!/bin/sh\nexec /Applications/Blender.app/Contents/MacOS/Blender "$@"\n' > ~/.local/bin/blender && chmod +x ~/.local/bin/blender`. No app: `brew install --cask blender`, then the same wrapper if `blender` is still not found. `broken` means an old symlink: replace it with the wrapper. | `brew upgrade --cask blender` only when `brew list --cask blender` succeeds; otherwise tell the user to update Blender.app themselves |
| playwright | `npm i -g playwright@latest` | same |
| xcode-simctl | Tell the user to install Xcode from the App Store and open it once. Not installable from here. | same |
| playwright-chromium | `npx -y playwright install chromium` | same |
| yt-dlp | `brew install yt-dlp` | `brew upgrade yt-dlp` (YouTube changes break old versions; upgrade before blaming the URL) |
| musicgen-venv | `uv venv --python 3.11 ~/.cache/video-studio/musicgen` then `uv pip install --python ~/.cache/video-studio/musicgen/bin/python torch transformers soundfile numpy` | same `uv pip install` with `-U` |
| zbar | `brew install zbar`, then `ffmpeg -version` | `brew upgrade zbar` |
| manim | `brew install pkg-config cairo pango` then `uv tool install manim` | `uv tool upgrade manim` |
| skill:manim-* | `npx -y skills add adithya-s-k/manim_skill --skill manim-composer manimce-best-practices -g -y` | `npx -y skills update -g -y` |

Notes that bite:

- `~/.local/bin` must be on PATH for the Blender wrapper. Check with `echo $PATH`; if it is absent, write
  the wrapper into `/opt/homebrew/bin` instead.
- Run Playwright's chromium install after the npm install, so the browser build matches the package.
- LaTeX for Manim `MathTex`: ask first, then `brew install --cask basictex`. Text-only Manim scenes do
  not need it.
- Plugin and skill updates load on the next Claude Code session. Say so in the report; the current
  session keeps the old skill text.

## 4. Narration credentials

When narration is wanted and `env:DEEPINFRA_API_KEY` or `env:DEEPINFRA_TTS_VOICE` is missing, tell the
user to add them to their shell profile themselves:

```bash
export DEEPINFRA_API_KEY=...        # DeepInfra API key
export DEEPINFRA_TTS_VOICE=...      # the cloned voice id
```

Never write, echo or commit the key. The skill only checks that the variables are set.

## 5. Verify and report

Run `bash scripts/check.sh` again. A second run of this skill on a fully set-up machine changes
nothing, which is the expected result. Report in this shape:

```
video-studio-setup: OK | PARTIAL | DECLINED
installed: <items>      updated: <items>      already ok: <count>
still missing: <item: reason>      (PARTIAL only)
restart needed: yes | no            (yes when a plugin or skill changed)
```

`OK` means every needed row is `ok`. `PARTIAL` lists what is still missing and why (a failed command
with its error line, a Node upgrade left to the user). `DECLINED` means the user said no at step 2.

## Error recovery

| Symptom | Fix |
|---|---|
| `uv tool install manim` fails building pycairo or manimpango | `brew install pkg-config cairo pango` was skipped or PKG_CONFIG_PATH is unset; install those and retry |
| `npx skills add` asks which agents | Add `-a claude-code`; `-y` alone skips only confirmations |
| `claude plugin update` says restart required | Expected. Report `restart needed: yes` |
| `bpy: couldn't find 'scripts/modules'` | `blender` is a symlink; replace it with the wrapper |
| `blender --version` prints nothing | The wrapper points to a moved app; rewrite it with the new path |
