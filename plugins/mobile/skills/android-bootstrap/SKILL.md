---
name: android-bootstrap
description: >-
  Scaffolds a native Android app (Kotlin, Compose, AGP 9) from zero, standalone or apps/mobile/android in a monorepo. Not for iOS.
  House convention: Gradle 9 + version catalog, Compose Material3, Navigation 3, Hilt/KSP,
  Retrofit + kotlinx.serialization, Room + DataStore, ViewModel + StateFlow, JUnit/Turbine, ktlint, a seeded
  /ping status screen. Use when the user wants to start, set
  up or scaffold a new Android or Kotlin app: "안드로이드 앱 세팅해줘", "코틀린 컴포즈 프로젝트 만들어줘",
  "apps/mobile/android 만들어줘", "bootstrap an Android app",
  "set up a Jetpack Compose project in our monorepo". Do NOT use for: an iOS or Swift app
  (ios-bootstrap), a whole project or two or more bootstrap legs in one ask like backend + web +
  mobile (project-setup), adding a screen or feature to an existing Android app (android-screen-creator) or generating
  that skill (android-screen-creator-bootstrap), a theme from design references
  (native-design-system-import), React Native, Flutter or Kotlin Multiplatform, or a Next.js web frontend (nextjs-bootstrap).
---

# Android Bootstrap (Kotlin, Compose, AGP 9, Hilt, Navigation 3)

Scaffolds a native Android app on the house convention. This file is the **control flow**:
run the phases in order, pass each phase's **gate**, and stop (don't cascade) on failure. File
contents live in `references/*.md`; read the referenced file at the top of each phase, then
write the files.

## Operating principles

- **Sequential with gates.** Phases 0 to 6 in order. Only advance when the gate passes.
- **Idempotent.** Check before writing. An existing file that matches the convention means the
  step is `skipped`. "Matches" is one test everywhere: the file is byte-equal to its reference
  block (placeholders substituted, one trailing newline), except the phase 2 build files
  (`settings.gradle.kts`, `gradle/libs.versions.toml`, `.gitignore`, `gradle.properties`,
  `.editorconfig`), which match when they hold every line of their block (scaffold.md,
  Idempotency) and get only their missing lines added. Every other existing file that differs is
  the user's code, so leave it and report the difference. `local.properties` is
  machine-specific and Android Studio rewrites it, so it matches when its `sdk.dir` line names
  the SDK phase 0 found. Compare in memory or under `ANDROID_ROOT/build/`: write no scratch
  file anywhere else. Re-running on a half-built project finishes it, it never clobbers it.
- **Stay inside `ANDROID_ROOT`.** Write nothing outside it, except creating its missing parent
  directories (`apps/mobile` in a monorepo). Repo-root files (`.env`, `.env.example`, `.gitignore`,
  `package.json`, `pnpm-workspace.yaml`, `docker-compose.yml`) and sibling apps are read-only
  here. If one of them "should" change, put it in the report as a suggestion; a later run must
  not act on an earlier run's suggestions either. Standalone, `ANDROID_ROOT` is the repo root,
  so the root `.gitignore` is this skill's own: phase 1 appends its missing lines to it and
  never replaces it. The rest of the list stays read-only in both layouts.
- **Confirm before side effects.** Phase 0 composes the `Plan:` line (step 5). Show it, then
  wait for a yes before any write or side-effect command, the wrapper script included, unless
  the user or the caller already said to proceed without asking: then continue without
  waiting, interactive or not, and the report's plan row records the values used. In a
  non-interactive run (subagent, `claude -p`, cron) with no such permission, print it and stop.
- **Exit codes from a log, never a pipe.** From phase 2 on, run every `./gradlew`
  command as `> build/<step>.log 2>&1; echo "rc=$?"` from `ANDROID_ROOT` (create `build/`
  first), then read the log tail on failure. Phase 1 writes `.gitignore` before the wrapper
  runs, so `.gradle/`, `build/` and every log are ignored from the moment they exist. `<step>` names the gate: `help`, `phase4`,
  `spotless-apply`, `spotless-check`, `verify`. The code blocks in the references show the bare
  commands; this wrapping applies to every one of them. Phase 0 probes, the phase 1 wrapper script and its `--version` gate run
  directly: their output is short and `ANDROID_ROOT` may not exist yet. `| tail` hides the exit code (bash has `PIPESTATUS`, zsh `pipestatus`; rely on neither).
  Logs live under `ANDROID_ROOT/build/`, never `/tmp`.
- **Fallback = stop + report, never fake.** On a failing gate report the phase, the exact
  error, and the smallest next action. Never claim a gate you did not run.
- **Pins are decisions, not suggestions.** Use `references/dependencies.md` as written. Several
  versions are coupled and "latest" breaks the build (compileSdk 37, KGP alignment).

## Checklist (drive this as your todo list)

| # | Phase | Reference | Gate |
|---|-------|-----------|------|
| 0 | Preflight, layout, inputs, `Plan:` line | none | JDK 25, SDK path + license file found, `Plan:` line composed; confirmed, or proceed given |
| 1 | `.gitignore` + Gradle wrapper | `references/scaffold.md` | `.gitignore` in place, `./gradlew --version` prints 9.8.2, `distributionSha256Sum` set |
| 2 | Build scaffold | `references/scaffold.md`, `references/dependencies.md` | `./gradlew help` exits 0 |
| 3 | App module + env + run script | `references/app.md`, `references/config-env.md`, `references/run-script.md` | `app/build.gradle.kts`, manifests, strings, `proguard-rules.pro`, debug network config, executable `scripts/run.sh` in place |
| 4 | Seed slice (server status) | `references/app.md` | `./gradlew assembleDebug testDebugUnitTest` green, 3 tests, Room schema JSON in `app/schemas/` |
| 5 | Format | `references/quality.md` | `spotlessApply` then `spotlessCheck` exits 0 |
| 6 | Verify + report | `references/quality.md`, `references/run-script.md` | `assembleDebug`, `testDebugUnitTest`, `lintDebug` and `spotlessCheck` green with evidence, `API_BASE_URL` correct, no `.env*` under `ANDROID_ROOT`, `scripts/run.sh` passes `bash -n` |

If a todo tool is available, create one todo per phase so progress is visible and resumable.

## Phase notes (flow control + gates)

**0. Preflight, layout, inputs.** Look before asking.

1. Toolchain. Gradle runs on JDK 25; a JDK 21 or 17 is not accepted. Take the first JDK 25
   from `$JAVA_HOME` if it is 25, `/usr/libexec/java_home -v 25`, Homebrew
   `$(brew --prefix openjdk@25)/libexec/openjdk.jdk/Contents/Home` (macOS), then `java` on
   PATH. `java_home` does not see Homebrew JDKs, so the third step is needed. This is the
   `jdk25` function in `assets/run.sh`; run it as written:

   ```bash
   jdk25() {
     for h in "${JAVA_HOME:-}" "$(/usr/libexec/java_home -v 25 2>/dev/null)" \
       "$(brew --prefix openjdk@25 2>/dev/null)/libexec/openjdk.jdk/Contents/Home" \
       "$(java -XshowSettings:properties -version 2>&1 | sed -n 's/^ *java\.home = //p')"; do
       case "$("$h/bin/java" -version 2>&1)" in *'version "25"'* | *'version "25.'*) echo "$h"; return 0 ;; esac
     done
     return 1
   }
   jdk25 || echo "no JDK 25"
   ```

   None found: interactively, put `brew install openjdk@25` (macOS; Temurin 25 elsewhere) in
   the side effects and install only after the user's yes, then run the check again;
   non-interactively, stop and report. Shell state does not survive between tool calls, so
   prefix every `gradlew` and wrapper-script command with `JAVA_HOME=<chosen path>`; the
   wrapper task and the build daemons then run on the same JDK. Android SDK: `$ANDROID_HOME`,
   then `~/Library/Android/sdk`, then `~/Android/Sdk`. The SDK must contain
   `licenses/android-sdk-license`; with it, AGP installs platform `android-37.2` and
   build-tools `36.0.0` (AGP 9.4.1's default, read from its `builder` jar on 2026-10-21) on
   first build. Without it, stop: accepting the SDK license is the
   user's act (`sdkmanager --licenses`, or opening Android Studio once). No `gradle` on PATH
   is fine, phase 1 does not need one.
2. Layout. Evidence decides before any question:
   - `pnpm-workspace.yaml`, `apps/`, or `apps/mobile/ios` present: **monorepo**,
     `ANDROID_ROOT=apps/mobile/android`. State it back, don't ask.
   - Empty or no workspace: ask once, standalone (`ANDROID_ROOT=.`, the Gradle root is the
     repo root) or monorepo (`apps/mobile/android`, room for `apps/api`, `apps/web`,
     `apps/mobile/ios`). Recommend standalone unless they mention another app.
   - `ANDROID_ROOT` already holds `settings.gradle.kts` or `gradlew`: this is a **resume**.
     Every later phase's idempotency check decides what is missing. If the existing
     `namespace` or applicationId differs from the one passed in, stop and ask which one is
     meant; do not silently keep either.
3. Inputs, asked once together if not passed in: app display name, and applicationId. Names
   come from the app name, never the checkout directory (clones and worktrees differ). Default
   applicationId: `com.<org>.<app>`, where `<app>` is the app name lowercased with
   non-alphanumerics removed (`Acme Shop` gives `acmeshop`; prefix a letter if it starts with a
   digit) and `<org>` comes from the user; with no answer use `com.example.<app>` and flag it in
   the report, because Google Play rejects the `com.example` namespace. The applicationId is
   also the Kotlin package and the `namespace`.
4. Side effects to list: Gradle 9.8.2 distribution download (about 150 MB), about 900 MB of
   dependencies into `${GRADLE_USER_HOME:-~/.gradle}` on a cold machine, SDK platform 37.2
   (`platforms;android-37.2`) and build-tools 36.0.0 written into the user's SDK by AGP, the
   JDK 25 install (only when step 1 found none; a JDK that is already there is not a side
   effect, so it is not listed as `(cached)` either), the wrapper script's checksum fetch
   (network, even on a resume), and writing into the target. One already satisfied stays in
   the list marked `(cached)`; it is not dropped. With `GUH=${GRADLE_USER_HOME:-~/.gradle}`,
   each is `(cached)` when its path exists: the distribution at
   `$GUH/wrapper/dists/gradle-9.8.2-bin/*/gradle-9.8.2`, the dependencies at
   `$GUH/caches/modules-2/files-2.1/com.android.tools.build/gradle/9.4.1` (AGP itself; its
   presence means an earlier build of this bundle ran, though a partly pruned cache can still
   fetch some libraries, so this mark is a best estimate), the platform at
   `<SDK>/platforms/android-37.2`, the build-tools at `<SDK>/build-tools/36.0.0`. The
   checksum fetch and the write are never `(cached)`: the fetch runs every time, and a resume
   still writes, only fewer files (`writing into the target (missing files only)`).
5. Compose the `Plan:` line:

   ```
   Plan: ANDROID_ROOT=<path> (<standalone|monorepo>), app=<name>, applicationId=<id>, JDK=25, SDK=<path>, side effects: <list>
   ```

   Show it and wait for a yes; with permission to proceed (the user's or the caller's),
   continue without waiting. The report's first row quotes it.

**Called from `toolkit:project-setup`:** the caller passes `ROOT`, `LAYOUT`, `ANDROID_ROOT`,
app name and applicationId, and says not to re-ask. Use them as given, skip step 3 and step 2's
layout question, and treat the caller's approval as the phase 0 confirmation. Still run step 1:
a missing SDK license is not something the orchestrator could have approved away. Still run
step 2's resume check: a `namespace` or applicationId that differs from the one passed in stops
the run here too. Then compose the `Plan:` line.

Gate: toolchain present, `ANDROID_ROOT`, app name, applicationId, JDK and SDK path decided,
`Plan:` line composed,
and confirmation received (or permission to proceed given).

**1. `.gitignore` + Gradle wrapper.** Read `references/scaffold.md` (phase 1). Create
`ANDROID_ROOT` if needed and write `.gitignore` (scaffold.md, `.gitignore`; standalone: append
its missing lines to the root one) before anything else, so the `.gradle/` the wrapper leaves
and every later log are ignored from the start. Then run
`bash <this skill>/scripts/gradle-wrapper.sh <ANDROID_ROOT> 9.8.2` from the repo root (the
`ANDROID_ROOT` argument resolves against your cwd, not the skill directory). It verifies both
the distribution and the generated jar against the published checksums, and must run before any
build script exists. Gate: as in the checklist.

**2. Build scaffold.** Read `references/scaffold.md` (phase 2) and
`references/dependencies.md`. Write `settings.gradle.kts`, root `build.gradle.kts`,
`gradle/libs.versions.toml`, `gradle.properties`, `.editorconfig` and
`local.properties`, and create the empty `app/` directory (`mkdir -p app`: `settings.gradle.kts`
includes `:app`, and Gradle refuses to configure a project whose directory is missing).
Gate: `./gradlew help > build/help.log 2>&1` exits 0. *Fallback:* a plugin that does not resolve
means a repository or pin problem; stop, every later phase compiles against these.

**3. App module + env.** Read `references/app.md` (phase 3) and `references/config-env.md`.
Write `app/build.gradle.kts` with `<REPO_ROOT_REL>` filled in (`../../..` for
`apps/mobile/android`, `.` standalone), the main and debug manifests, `strings.xml`,
`proguard-rules.pro`, and the debug network security config. The API URL derives from
`API_PORT` in the repo-root `.env`; this skill adds no env keys and creates no `.env*` files.
Then read `references/run-script.md` and copy `assets/run.sh` to `scripts/run.sh`: the one command
that boots an emulator if none is running, installs the debug build and launches it.
Gate: files in place; the build gate is phase 4's.

**4. Seed slice.** Read `references/app.md` (phase 4). Write `App`, `MainActivity` with the
Navigation 3 host, the `status/` feature (API, entity, DAO, repository, Hilt module,
ViewModel, screen), `di/NetworkModule`, `data/AppDatabase`, `di/StorageModule`, and the
ViewModel test. This is the proof that DI, networking, storage, state and UI are actually
wired; it needs no running backend because the test uses a fake. Gate:
`./gradlew assembleDebug testDebugUnitTest` green with 3 tests (`FROM-CACHE` and `UP-TO-DATE`
are acceptable here on any run, a first one included: the build cache in `GRADLE_USER_HOME` is
shared, the cache key is the inputs, and on a resume the test XML may be the previous run's;
phase 6's `--rerun-tasks` is the run that counts), and the exported schema
`app/schemas/<applicationId>.data.AppDatabase/1.json` exists. It is source, so `.gitignore` leaves it
alone; this skill commits nothing, so the report's Next line tells the user to commit it with the rest of the scaffold.
*If the user asked for a bare skeleton,* write only `App.kt` and the skeleton `MainActivity`
(`references/app.md`, "Skeleton variant"), trim `strings.xml` to `app_name`, skip the rest of
this phase, say which wiring is consequently unproven, and write the report's test row as
`n/a (skeleton, phase 4 skipped)`. The manifest phase 3 wrote then still resolves `.App` and
`.MainActivity`, and `assembleDebug` alone is this phase's gate.

**5. Format.** Read `references/quality.md`. `spotlessApply`, then `spotlessCheck`.

**6. Verify + report.** Read `references/quality.md` (phase 6) and run the full gate with
`--continue --rerun-tasks --no-daemon`, then the evidence checks and the run script check in
`references/run-script.md`. Never `./gradlew --stop`. Report:

```
Android 앱 세팅: <ANDROID_ROOT> (<layout>), <applicationId>

| Gate | Result | Evidence |
|---|---|---|
| plan | as run | Plan: ANDROID_ROOT=apps/mobile/android (monorepo), app=..., applicationId=..., JDK=25, SDK=..., side effects: ... |
| wrapper | pass | Gradle 9.8.2, <the script's last line: what it verified> |
| assembleDebug | pass | app-debug.apk |
| testDebugUnitTest | pass | 3 tests, 0 failures |
| lintDebug | pass | 0 errors; warnings listed (MissingApplicationIcon expected) |
| spotlessCheck | pass | |
| API_BASE_URL (debug) | pass | http://10.0.2.2:<API_PORT>/ (from <.env, .env.example or the default 9999: name which>) |
| no .env under ANDROID_ROOT | pass | |
| scripts/run.sh | pass | executable, bash -n clean, not launched (it boots an emulator) |

Unverified: running on an emulator or device (scripts/run.sh does it); the app reaching a live backend /ping<; the backend's /ping prefix exclusion, when app.md's check could not confirm it>; the Room database and DataStore are not exercised on a device by any test (Room's KSP processor checks the SQL at compile time); a physical device needs adb reverse plus -PapiBaseUrl (config-env.md); release URL is a placeholder (-PapiBaseUrl).
Next: <the smallest next action>
- <each follow-up from the paragraph below that applies, one line each>
```

Write the prose in the user's language. The table's Gate and Result cells, the line labels
(`Unverified:`, `Next:`), commands, paths and status words (`pass`, `skipped`, `not run`) stay
in the template's English with its `<...>` placeholders filled in; everything after a label is
prose. The plan row's Evidence is the phase 0 line verbatim, and that line's side-effect list
is comma-separated in the order step 4 gives them, each with its size as step 4 states it and
`(cached)` right after the item it applies to, paths written out (not `$GUH`).

Every skip and failure gets a row. The rows are gates, as above, and every gate runs on a
resume too, with fresh evidence. A resume adds one row right after the plan row,
`files | skipped (N present, matching)` (or `partial (N matching, M differs, K written)` with
the differing paths as Evidence), where N counts the files this skill writes from the
references: the phase 2 build files and `local.properties`, every `###` file in app.md for the
mode in use, and `scripts/run.sh`. The wrapper's own files are its row, not part of N, and the
wrapper row then quotes the script's `skipped` line.
When the port came from `.env`, say so: `.env` is local and gitignored, so a clone or CI
without it builds against `.env.example`'s port instead.

Next-step skills are named the way a marketplace install lists them (`mobile:<name>`,
`toolkit:<name>`); a copy under `.claude/skills/` lists the same skill without the prefix. The
prefix is the plugin: `mobile` and `toolkit` are two plugins of the ggyul-skills marketplace,
which this skill ships in. If the session lists neither form, still name the step and the
skill in the prefixed form, and add that it needs that plugin installed. Close by naming what comes next rather than leaving it
implied: `scripts/run.sh` to boot an emulator and launch the app, or open `ANDROID_ROOT` (not the
repo root) in Android Studio; in the monorepo, a root `"android": "bash apps/mobile/android/scripts/run.sh"`
script as a suggestion; `mobile:ios-bootstrap` for the
iOS twin; `mobile:native-design-system-import` for a brand theme from references, then
`mobile:android-screen-creator-bootstrap` to generate the repo's screen skill (theme first, so its
harvest reads real tokens); when the backend publishes `packages/contracts/openapi.json`, generate the API client
from it (openapi-generator `kotlin`, `jvm-retrofit2`, `kotlinx_serialization`) instead of
hand-writing DTOs; a CI job filtered on `apps/mobile/android/**`. None of these run from here.

## Standalone vs monorepo: what actually differs

| | standalone (`ANDROID_ROOT=.`) | monorepo (`ANDROID_ROOT=apps/mobile/android`) |
|--|--|--|
| Gradle root | repo root | `apps/mobile/android`, its own `settings.gradle.kts` and `gradlew` |
| `<REPO_ROOT_REL>` in `app/build.gradle.kts` | `.` | `../../..` |
| `.gitignore` | repo root, missing lines appended | `apps/mobile/android/.gitignore`, root one untouched |
| JS workspace | none | none: no `package.json` here, so pnpm ignores the directory |

Everything else is identical, which is why the layout is a phase 0 variable and not two skills.
Do not add a `package.json` wrapper or root scripts for Gradle; in the monorepo, the report
always suggests the root `"android": "bash apps/mobile/android/scripts/run.sh"` script, and the
user decides.

## Out of scope

OpenAPI client generation, Kotlin Multiplatform, CI workflows, signing configs and keystores,
Play publishing, flavors, launcher icons and a custom theme, encrypted storage and
Keystore-backed secrets, analytics and crash reporting, and `build-logic` convention plugins
(introduce them when a second Android module appears). These are per-project decisions: don't
scaffold them and don't flag their absence as a gap. Adding screens or features to an app this skill created is not a re-run of this
skill: generate the repo's `android-screen-creator` once with `mobile:android-screen-creator-bootstrap`
and build screens with it. A custom theme from references is `mobile:native-design-system-import`.
Release signing, environments, CI and Play or Firebase distribution are `mobile:mobile-release`; it adds
build types rather than flavors, so the task names above keep working.
