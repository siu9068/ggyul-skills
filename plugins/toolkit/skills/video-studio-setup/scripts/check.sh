#!/usr/bin/env bash
# Report what the video-studio pipeline needs and what this machine has. Read-only, installs nothing.
# Output: one row per item, tab-separated: <item> <ok|missing|old|broken> <detail>
set -u
row() { printf '%s\t%s\t%s\n' "$1" "$2" "$3"; }
skill_dir() { for d in "$HOME/.agents/skills/$1" "$HOME/.claude/skills/$1"; do [ -f "$d/SKILL.md" ] && { echo "$d"; return; }; done; }

if command -v node >/dev/null; then
  v=$(node -v); major=${v#v}; major=${major%%.*}
  [ "$major" -ge 22 ] && row node ok "$v" || row node old "$v (HyperFrames needs 22+)"
else row node missing "-"; fi

for t in ffmpeg ffprobe; do
  command -v $t >/dev/null && row $t ok "$($t -version 2>/dev/null | head -1 | cut -d' ' -f3)" || row $t missing "-"
done

hf=$(claude plugin list 2>/dev/null | grep -A1 'hyperframes@hyperframes' | sed -n 's/.*Version: //p')
if [ -n "$hf" ]; then
  latest=$(gh api repos/heygen-com/hyperframes/releases/latest --jq .tag_name 2>/dev/null | sed 's/^v//')
  if [ -n "$latest" ] && [ "$latest" != "$hf" ]; then row hyperframes-plugin old "$hf (latest $latest)"
  else row hyperframes-plugin ok "$hf"; fi
else row hyperframes-plugin missing "-"; fi

for s in remotion-create remotion-render technical-video-script manim-composer manimce-best-practices; do
  d=$(skill_dir $s); [ -n "$d" ] && row "skill:$s" ok "$d" || row "skill:$s" missing "-"
done

# --version runs without Python; a symlinked binary passes it and then crashes on bpy, so import bpy.
if command -v blender >/dev/null; then
  if blender -b --factory-startup --python-expr "import bpy; print('BPY_OK')" 2>&1 | grep -q BPY_OK; then
    row blender ok "$(blender --version 2>/dev/null | head -1)"
  else row blender broken "on PATH but bpy fails to load (a symlink, not a wrapper?)"; fi
elif [ -x /Applications/Blender.app/Contents/MacOS/Blender ]; then row blender missing "app installed, not on PATH"
else row blender missing "-"; fi

command -v yt-dlp >/dev/null && row yt-dlp ok "$(yt-dlp --version 2>/dev/null)" \
  || row yt-dlp missing "needed only for music from YouTube outside the Audio Library"

MG="$HOME/.cache/video-studio/musicgen/bin/python"
[ -x "$MG" ] && "$MG" -c "import torch, transformers, soundfile" 2>/dev/null \
  && row musicgen-venv ok "$MG" || row musicgen-venv missing "needed only when music is generated"

command -v zbarimg >/dev/null && row zbar ok "$(zbarimg --version 2>/dev/null)" \
  || row zbar missing "needed only to verify end-card QR codes"

dd="${DEVELOPER_DIR:-$(xcode-select -p 2>/dev/null)}"
case "$dd" in */CommandLineTools|"") dd=/Applications/Xcode.app/Contents/Developer ;; esac
DEVELOPER_DIR="$dd" xcrun simctl help >/dev/null 2>&1 && row xcode-simctl ok "$dd" \
  || row xcode-simctl missing "needed only for iOS recordings; install Xcode"
adb=$(command -v adb || ls "$HOME/Library/Android/sdk/platform-tools/adb" 2>/dev/null || true)
[ -n "$adb" ] && row adb ok "$adb" \
  || row adb missing "needed only for Android recordings; brew install --cask android-platform-tools"

command -v manim >/dev/null && row manim ok "$(manim --version 2>/dev/null | head -1)" || row manim missing "-"

if [ -d "$(npm root -g 2>/dev/null)/playwright" ]; then
  row playwright ok "$(node -p "require('$(npm root -g)/playwright/package.json').version" 2>/dev/null)"
else row playwright missing "global npm package"; fi
compgen -G "$HOME/Library/Caches/ms-playwright/chromium*" >/dev/null || compgen -G "$HOME/.cache/ms-playwright/chromium*" >/dev/null \
  && row playwright-chromium ok "-" || row playwright-chromium missing "-"

for e in DEEPINFRA_API_KEY DEEPINFRA_TTS_VOICE; do
  [ -n "${!e:-}" ] && row "env:$e" ok "set" || row "env:$e" missing "needed only for narration"
done
