# Sourced by verify.sh and by mobile-release-connect's scripts: finds the Fastfile mobile-release wrote under
# $ROOT and reads its CONFIG, the one place the layout and the channels are recorded.
# mr_layout sets F (the Fastfile), MOBILE (absolute, the directory holding fastlane/) and REL (MOBILE relative
# to ROOT, "." for the root); it prints why and returns 1 when there is none, or more than one.
# cfg <key> prints one CONFIG value ("" when the line is absent, e.g. the other platform's keys).

mr_layout() {
  local hits n
  hits="$(find "$ROOT" -maxdepth 5 \( -name node_modules -o -name Pods -o -name vendor -o -name .git -o -name build \
    -o -name .mobile-release -o -name DerivedData \) -prune -o -path '*/fastlane/Fastfile' -print0 2>/dev/null \
    | xargs -0 grep -l 'written by mobile:mobile-release' 2>/dev/null)"
  n="$(printf '%s\n' "$hits" | grep -c .)"
  [ "$n" = 1 ] || { [ "$n" = 0 ] && echo "no fastlane/Fastfile from mobile-release under $ROOT; run mobile:mobile-release first" >&2 \
    || echo "more than one mobile-release Fastfile under $ROOT: $(echo $hits)" >&2; return 1; }
  F="$hits"; MOBILE="$(cd "$(dirname "$F")/.." && pwd)"; REL="${MOBILE#"$ROOT"}"; REL="${REL#/}"; REL="${REL:-.}"
}
cfg() { sed -nE "s/^ *(\"$1\" => |$1: )\"([^\"]*)\".*/\\2/p" "$F" | head -1; }
