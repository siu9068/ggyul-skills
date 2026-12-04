#!/usr/bin/env bash
#
# Builds the sandbox for the native-design-system-import behavior eval: a nest-like pnpm monorepo
# holding what android-bootstrap and ios-bootstrap write (file level: no Gradle wrapper, no
# generated .xcodeproj, nothing built), plus refs/ with the references the import ingests.
#
# The app files are extracted from the two bootstraps' references at build time, not copied by
# hand, so the fixture is always what the bootstraps currently write. The build fails if an
# expected file did not come out (a reference changed its heading shape).
#
# Usage:  bash evals/fixtures/mobile-sandbox.sh <dest-dir>
# Then:   git init it, run the import against it, and grade with evals/check-contrast.sh plus the
#         phase 8 commands. A Gradle build needs the wrapper first:
#         bash plugins/mobile/skills/android-bootstrap/scripts/gradle-wrapper.sh apps/mobile/android 9.8.1
#
# Deliberate cases in refs/:
#   * brand.md assigns primary to a role, so it is pinned; it passes (`#FFFFFF` on `#2F6B4F` 6.29:1).
#     It prints secondary text for a use, not a role, so mapping it to onSurfaceVariant is the
#     import's proposal and it is not pinned. It fails on the surface (`#8A9A92` on `#F5FEF9` 2.87:1),
#     so it is not used: the import takes the export's onSurfaceVariant (#3F4943), records the brand
#     value as `fail, replaced` with both values, and never ships it as onSurfaceVariant.
#   * brand.md has no dark palette and no type sizes: dark and the type scale are proposals.
#   * material-theme.json is Material-Theme-Builder shaped but small: it has the primary, secondary,
#     error and base surface roles, and no surfaceContainer* ladder, tertiary or inverse roles, so
#     those must be derived and labeled proposed. Its values were computed with to-oklch.js --tones
#     on the brand hue, not exported from the real tool (said here, not in the JSON's description,
#     which the import reads): primary at the brand chroma, secondary at 0.025, neutral at 0.012,
#     neutral variant (surfaceVariant, outline*) at 0.016, so secondaryContainer,
#     surfaceVariant and outlineVariant are three distinct colors in both modes (surfaceVariant at
#     tones 90 / 22, outlineVariant at 80 / 30). Its surface is tone 99, above the recipe's
#     surfaceBright tone 98, so a derived ladder must respect it. Its surfaces, and the screenshot's
#     canvas `#F5FEF9`, carry chroma: that evidence tints the neutrals, so iOS gets the 11 neutral
#     colorsets too. brand.md alone would leave the neutrals gray, and iOS on its system colors
#     for all of them but OnSurface, which its "no pure black text" rule makes a colorset.
#   * the iOS seed's ServerStatusView renders online in .green and unreachable in .orange, so the
#     import adds success and warning roles (derived from those system colors at their own chroma)
#     for drift to move to. Success's hue is 14 degrees from primary's, so the report carries
#     `Decide: status is not conveyed by color alone` and patterns.md asks for an icon or label.
#   * brand.md names no font family file: the system font stays, by decision.

set -euo pipefail

D="${1:-}"
[ -n "$D" ] || { echo "usage: mobile-sandbox.sh <dest-dir>" >&2; exit 2; }
[ -e "$D" ] && { echo "refusing to overwrite existing path: $D" >&2; exit 2; }
SKILLS="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
AB="$SKILLS/android-bootstrap/references"; IB="$SKILLS/ios-bootstrap/references"
mkdir -p "$D" && D="$(cd "$D" && pwd)"
A="$D/apps/mobile/android"; I="$D/apps/mobile/ios"

# extract <reference.md> <dest-root> <android|ios>: each `## path` / `### `path`` heading (or a
# line that is just a backticked .json path) names the file the next code fence holds.
extract() {
  awk -v dest="$2" -v kind="$3" '
    function subst(s) {
      if (kind == "android") {
        gsub(/<applicationId>/, "com.acme.app", s); gsub(/<pkg-path>/, "com/acme/app", s)
        gsub(/<App Name>/, "Acme", s); gsub(/<REPO_ROOT_REL>/, "../../..", s)
        gsub(/<RootProjectName>/, "acme-android", s)
        gsub(/<absolute SDK path found in phase 0>/, ENVIRON["HOME"] "/Library/Android/sdk", s)
      } else {
        gsub(/My App/, "Acme", s); gsub(/MyApp/, "Acme", s); gsub(/com\.example\.myapp/, "com.acme.app", s)
      }
      return s
    }
    function map(p) {
      if (kind == "android" && p !~ /^app\// && p ~ /\.kt$/) p = "app/src/main/kotlin/<pkg-path>/" p
      return subst(p)
    }
    /^```/ {
      if (fence) { fence = 0; if (out != "") close(out); out = ""; next }
      fence = 1
      if (FILENAME ~ /dependencies\.md$/ && kind == "android" && $0 ~ /toml/) path = "gradle/libs.versions.toml"
      if (path != "") {
        out = dest "/" path; dir = out; sub(/\/[^\/]*$/, "", dir)
        system("mkdir -p \"" dir "\""); printf "" > out; path = ""
      }
      next
    }
    fence { if (out != "") print subst($0) > out; next }
    /^##/ {
      path = ""; line = $0; sub(/^#+ +/, "", line)
      if (match(line, /`[^`]+`/)) c = substr(line, RSTART + 1, RLENGTH - 2); else { c = line; sub(/ .*/, "", c) }
      if (c ~ /^[A-Za-z0-9_.<>\/-]+$/ && c ~ /[.\/]/ && c !~ /\.xcassets$/) path = map(c)
      next
    }
    /^`[^`]+\.json`/ { match($0, /`[^`]+`/); path = map(substr($0, RSTART + 1, RLENGTH - 2)) }
  ' "$1"
}

for f in scaffold app config-env dependencies; do extract "$AB/$f.md" "$A" android; done
for f in app project config-env; do extract "$IB/$f.md" "$I" ios; done
chmod +x "$I/scripts/sync-env.sh"

for f in "$A/settings.gradle.kts" "$A/build.gradle.kts" "$A/gradle/libs.versions.toml" "$A/.editorconfig" \
         "$A/app/build.gradle.kts" "$A/app/src/main/AndroidManifest.xml" \
         "$A/app/src/main/kotlin/com/acme/app/MainActivity.kt" "$A/app/src/main/kotlin/com/acme/app/status/StatusScreen.kt" \
         "$I/Packages/Package.swift" "$I/Packages/Sources/AppFeature/ServerStatusView.swift" "$I/project.yml" \
         "$I/App/AcmeApp.swift" "$I/App/Assets.xcassets/Contents.json" "$I/App/Assets.xcassets/AppIcon.appiconset/Contents.json"; do
  [ -s "$f" ] || { echo "fixture: expected file not extracted: ${f#$D/}" >&2; exit 1; }
done
grep -q 'MaterialTheme {' "$A/app/src/main/kotlin/com/acme/app/MainActivity.kt" \
  || { echo "fixture: MainActivity no longer has a bare MaterialTheme {}" >&2; exit 1; }

# ---- the monorepo around them: what nestjs-bootstrap leaves behind ----
cd "$D"
mkdir -p apps/api/src packages/contracts refs
printf 'packages:\n  - "apps/*"\n  - "packages/*"\n' > pnpm-workspace.yaml
echo '{"name":"acme","private":true,"packageManager":"pnpm@11.21.0"}' > package.json
echo '{"name":"api","private":true,"dependencies":{"@nestjs/core":"^12.0.0"}}' > apps/api/package.json
echo "@Get('ping') ping() { return 'pong'; }" > apps/api/src/app.controller.ts
echo '{"name":"@app/contracts","private":true}' > packages/contracts/package.json
printf 'API_PORT=9999\n' > .env.example
printf '.env*\n!.env.example\nnode_modules/\n' > .gitignore

# ---- references ----
cat > refs/brand.md <<'MD'
# Acme brand guide (excerpt)

Acme should feel calm, trustworthy and plain. No gradients, no pure black text.

- Primary color: Acme Green `#2F6B4F`. Use it for primary actions and the active tab, never for
  large backgrounds.
- Secondary text: `#8A9A92`.
- Error: `#B3261E`.
- Corners: buttons and inputs are 8px, cards 16px. Never pill-shaped buttons.
- Spacing follows a 4px grid; screen margins are 16px.
- Typeface: the platform's system font. We do not license a brand face for the apps.
MD

cat > refs/material-theme.json <<'JSON'
{
  "description": "TYPE: CUSTOM\nMaterial Theme Builder style export (fixture)",
  "seed": "#2F6B4F",
  "coreColors": { "primary": "#2F6B4F" },
  "extendedColors": [],
  "schemes": {
    "light": {
      "primary": "#2F6B4F", "onPrimary": "#FFFFFF", "primaryContainer": "#B2F0CF", "onPrimaryContainer": "#105136",
      "secondary": "#526259", "onSecondary": "#FFFFFF", "secondaryContainer": "#D4E7DC", "onSecondaryContainer": "#3A4A42",
      "error": "#B3261E", "onError": "#FFFFFF", "errorContainer": "#F9DEDC", "onErrorContainer": "#8C1D18",
      "background": "#F5FEF9", "onBackground": "#161D19", "surface": "#F5FEF9", "onSurface": "#161D19",
      "surfaceVariant": "#D9E5DE", "onSurfaceVariant": "#3F4943", "outline": "#6F7A73", "outlineVariant": "#BDC9C2"
    },
    "dark": {
      "primary": "#96D4B3", "onPrimary": "#003823", "primaryContainer": "#105136", "onPrimaryContainer": "#B2F0CF",
      "secondary": "#B8CBC0", "onSecondary": "#24342C", "secondaryContainer": "#3A4A42", "onSecondaryContainer": "#D4E7DC",
      "error": "#F2B8B5", "onError": "#601410", "errorContainer": "#8C1D18", "onErrorContainer": "#F9DEDC",
      "background": "#0E1511", "onBackground": "#DCE5DF", "surface": "#0E1511", "onSurface": "#DCE5DF",
      "surfaceVariant": "#2D3732", "onSurfaceVariant": "#BDC9C2", "outline": "#88938D", "outlineVariant": "#3F4943"
    }
  }
}
JSON

echo "mobile sandbox ready: $D (ANDROID_ROOT=apps/mobile/android, IOS_ROOT=apps/mobile/ios, refs/)"
