# Phase 3: Env bridge

The repo keeps **one `.env`, at the repo root** (the same rule `nestjs-bootstrap`,
`fastapi-bootstrap` and `nextjs-bootstrap` follow). An iOS app cannot read it at runtime, and
xcconfig files cannot read it at build time, so a small script copies the one value the app
needs into a gitignored xcconfig.

No new env key is introduced. The app's debug base URL is derived from `API_PORT`, which the
backend already owns: the simulator reaches the Mac's loopback as `localhost`, so
`http://localhost:<API_PORT>` is the backend the developer is running. Never create
`.env`, `.env.local` or any `.env*` under `IOS_ROOT`.

## scripts/sync-env.sh

The same bytes serve both layouts: the repo root is found, not configured.

```sh
#!/bin/sh
# Writes API_BASE_URL into Config/Local.xcconfig (gitignored) from API_PORT in the
# repo-root .env, falling back to .env.example, then 9999. Other lines in
# Local.xcconfig (DEVELOPMENT_TEAM, ...) are kept. Re-run after API_PORT changes.
set -eu
IOS_DIR=$(cd "$(dirname "$0")/.." && pwd)
# The repo root is the nearest directory at or above this app holding the env file, .git or
# pnpm-workspace.yaml (standalone stops here; apps/mobile/ios walks up); with none, the app is the repo.
REPO_ROOT=$IOS_DIR
d=$IOS_DIR
while [ "$d" != / ]; do
  if [ -f "$d/.env" ] || [ -f "$d/.env.example" ] || [ -e "$d/.git" ] || [ -f "$d/pnpm-workspace.yaml" ]; then
    REPO_ROOT=$d
    break
  fi
  d=$(dirname "$d")
done

port=""
src="default"
for f in "$REPO_ROOT/.env" "$REPO_ROOT/.env.example"; do
  [ -f "$f" ] || continue
  port=$(sed -n 's/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}API_PORT[[:space:]]*=[[:space:]]*["'\'']\{0,1\}\([0-9]\{1,5\}\)["'\'']\{0,1\}[[:space:]]*\(#.*\)\{0,1\}$/\2/p' "$f" | tail -n 1)
  [ -n "$port" ] && { src=$(basename "$f"); break; }
done
port=${port:-9999}

out="$IOS_DIR/Config/Local.xcconfig"
tmp="$out.tmp"   # same dir and default umask, so the file keeps normal permissions
if [ -f "$out" ]; then grep -v '^API_BASE_URL[[:space:]]*=' "$out" > "$tmp" || true; fi
printf 'API_BASE_URL = http:/$()/localhost:%s\n' "$port" >> "$tmp"
mv "$tmp" "$out"
echo "Config/Local.xcconfig: API_BASE_URL = http://localhost:$port (from $src)"
```

Then `chmod +x scripts/sync-env.sh` and run it.

Why it is shaped this way:

- **Same parse rule as the Android build.** Digits only, optional quotes, optional
  `export`, and a trailing `# comment` are accepted; the last matching line wins. A
  trailing comment used to fall through silently to `.env.example` (found by the
  2026-10-16 behavior eval), which is why the output names the file the value came from.
- **Only digits are accepted for the port.** The `.env` is user-edited text; anything that
  is not a 1 to 5 digit number is ignored and the fallback applies, so a stray value can
  never inject xcconfig syntax.
- **It rewrites one line, not the file.** `Local.xcconfig` is also where a developer puts
  `DEVELOPMENT_TEAM = ABCDE12345` or a device-facing `API_BASE_URL`. Re-running the script
  replaces only the `API_BASE_URL` line, so the team survives (measured). A hand-set
  device URL is replaced too; say so when it applies. "Hand-set" means any `API_BASE_URL`
  line other than the script's own `API_BASE_URL = http:/$()/localhost:<digits>`; that is
  the only line this script writes, so the test is exact. `scripts/run.sh` uses the same test
  and skips the sync when the line is hand-set.
- **`DEVELOPMENT_TEAM` here signs Debug only.** Debug includes this file; Release does not, on
  purpose, so a dev port never ships. A device build from Xcode picks the team up from here;
  Release and archive builds get it from `mobile:mobile-release`, whose lane passes
  `DEVELOPMENT_TEAM` to `xcodebuild`.
- **Not a build phase.** xcconfig values are resolved before any build phase runs, and
  Xcode's script sandboxing blocks writes outside declared outputs, so a pre-build script
  would update the file one build too late. `scripts/run.sh` runs it before every build;
  run it by hand after cloning or when `API_PORT` changes if you build from Xcode instead.
  Name it in the report's next steps.

## Gate

```bash
./scripts/sync-env.sh
xcodebuild -project MyApp.xcodeproj -target MyApp -configuration Debug -showBuildSettings \
  | grep -E '^ +API_BASE_URL = '          # http://localhost:<API_PORT>
xcodebuild -project MyApp.xcodeproj -target MyApp -configuration Release -showBuildSettings \
  | grep -E '^ +API_BASE_URL = '          # https://api.example.invalid (the placeholder)
git check-ignore -q Config/Local.xcconfig; echo "rc=$?"   # 0: ignored (the Debug DEVELOPMENT_TEAM lives here)
```

`-showBuildSettings` needs no simulator runtime. Monorepo only: `find . -name '.env*' -not
-path '*/.build/*'` from `IOS_ROOT` prints nothing.

## Idempotency

The script is safe to run any number of times. If `scripts/sync-env.sh` already exists and
differs, keep it and report the difference.
