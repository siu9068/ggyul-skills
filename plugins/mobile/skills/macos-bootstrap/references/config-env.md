# Phase 3: Env bridge

The repo keeps **one `.env`, at the repo root** (the same rule `nestjs-bootstrap`,
`fastapi-bootstrap`, `nextjs-bootstrap` and `ios-bootstrap` follow). A sandboxed Mac app
cannot read it at runtime (the file is outside its container), and xcconfig files cannot read
it at build time, so a small script copies the one value the app needs into a gitignored
xcconfig.

No new env key is introduced. The app runs on the same Mac as the backend, so the debug base
URL is `http://localhost:<API_PORT>`, derived from the `API_PORT` the backend already owns.
Never create `.env`, `.env.local` or any `.env*` under `MACOS_ROOT`.

## scripts/sync-env.sh

Set `REPO_ROOT` for the layout: `$(cd "$MACOS_DIR/../../.." && pwd)` in the monorepo
(`apps/desktop/macos`), plain `$MACOS_DIR` standalone.

```sh
#!/bin/sh
# Writes API_BASE_URL into Config/Local.xcconfig (gitignored) from API_PORT in the
# repo-root .env, falling back to .env.example, then 9999. Other lines in
# Local.xcconfig (DEVELOPMENT_TEAM, ...) are kept. Re-run after API_PORT changes.
set -eu
MACOS_DIR=$(cd "$(dirname "$0")/.." && pwd)
REPO_ROOT=$(cd "$MACOS_DIR/../../.." && pwd)

port=""
src="default"
for f in "$REPO_ROOT/.env" "$REPO_ROOT/.env.example"; do
  [ -f "$f" ] || continue
  port=$(sed -n 's/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}API_PORT[[:space:]]*=[[:space:]]*["'\'']\{0,1\}\([0-9]\{1,5\}\)["'\'']\{0,1\}[[:space:]]*\(#.*\)\{0,1\}$/\2/p' "$f" | tail -n 1)
  [ -n "$port" ] && { src=$(basename "$f"); break; }
done
port=${port:-9999}

out="$MACOS_DIR/Config/Local.xcconfig"
tmp="$out.tmp"   # same dir and default umask, so the file keeps normal permissions
if [ -f "$out" ]; then grep -v '^API_BASE_URL[[:space:]]*=' "$out" > "$tmp" || true; fi
printf 'API_BASE_URL = http:/$()/localhost:%s\n' "$port" >> "$tmp"
mv "$tmp" "$out"
echo "Config/Local.xcconfig: API_BASE_URL = http://localhost:$port (from $src)"
```

Then `chmod +x scripts/sync-env.sh` and run it.

Why it is shaped this way:

- **Same parse rule as the iOS and Android builds.** Digits only, optional quotes, optional
  `export`, and a trailing `# comment` are accepted; the last matching line wins. The output
  names the file the value came from, so a fall-through to `.env.example` is visible.
- **Only digits are accepted for the port.** The `.env` is user-edited text; anything that
  is not a 1 to 5 digit number is ignored and the fallback applies, so a stray value can
  never inject xcconfig syntax.
- **It rewrites one line, not the file.** `Local.xcconfig` is also where a developer puts
  `DEVELOPMENT_TEAM`, `CODE_SIGN_IDENTITY = Apple Development` or a LAN-facing
  `API_BASE_URL`. Re-running the script replaces only the `API_BASE_URL` line. A hand-set
  URL is replaced too; say so when it applies.
- **Not a build phase.** xcconfig values are resolved before any build phase runs, and
  Xcode's script sandboxing blocks writes outside declared outputs, so a pre-build script
  would update the file one build too late. It is a manual step: after cloning, and when
  `API_PORT` changes. Name it in the report's next steps.

## Gate

```bash
./scripts/sync-env.sh
xcodebuild -project MyApp.xcodeproj -target MyApp -configuration Debug -showBuildSettings \
  | grep -E '^ +API_BASE_URL = '          # http://localhost:<API_PORT>
xcodebuild -project MyApp.xcodeproj -target MyApp -configuration Release -showBuildSettings \
  | grep -E '^ +API_BASE_URL = '          # https://api.example.invalid (the placeholder)
git check-ignore -q Config/Local.xcconfig; echo "rc=$?"   # 0: ignored (DEVELOPMENT_TEAM lives here)
```

`-showBuildSettings` needs Xcode. Without it (the reduced ladder), check the file instead:
`grep '^API_BASE_URL' Config/Local.xcconfig` prints `http:/$()/localhost:<API_PORT>`.
Monorepo only: `find . -name '.env*' -not -path '*/.build/*'` from `MACOS_ROOT` prints
nothing.

## Idempotency

The script is safe to run any number of times. If `scripts/sync-env.sh` already exists and
differs, keep it and report the difference.
