# Phases 5 and 6: quality gates and verify

All commands run from `ANDROID_ROOT`, each prefixed with `JAVA_HOME=<path chosen in phase 0>`
(shell state does not survive between tool calls, so an earlier `export` is gone). Capture
exit codes with `> build/<step>.log 2>&1; echo "rc=$?"`, not a pipe (SKILL.md).

## The gate set

| Gate | Task | What it proves |
|---|---|---|
| build | `assembleDebug` | catalog, plugins, Hilt/KSP codegen, Compose compiler and manifest merge all agree |
| unit tests | `testDebugUnitTest` | the seed slice's state logic, on the JVM, no emulator |
| Android lint | `lintDebug` | manifest, resources and API-level misuse. Errors fail the gate. Warnings never fail it: list each in the report. `MissingApplicationIcon` is the one expected warning (launcher icons are out of scope); any other is reported as found. The checks that only announce newer versions (`AndroidGradlePluginVersion`, `GradleDependency`, `NewerVersionAvailable`) are disabled in `app/build.gradle.kts`: their advice contradicts the pins, and their answer changes from day to day (two of them appeared five days after the pins were measured) |
| format | `spotlessCheck` | ktlint style on `*.kt` and `*.gradle.kts` |

Instrumented tests (`connectedDebugAndroidTest`) need a running emulator or device and are not
part of this gate. Screenshot tests need AGP 9.5 test suites (alpha as of 2026-10-16); leave
them out.

## Phase 5: format first, then check

```bash
mkdir -p app/build build && touch app/build/.pre-spotless
./gradlew spotlessApply > build/spotless-apply.log 2>&1; echo "rc=$?"
find . -newer app/build/.pre-spotless \( -name '*.kt' -o -name '*.kts' \) -not -path '*/build/*'
./gradlew spotlessCheck > build/spotless-check.log 2>&1; echo "rc=$?"
```

Run `spotlessApply` only on a newly created tree. On resumes, skip the first three lines and
correct only formatting from this run by hand. Code written by an agent nearly always has some ktlint
violation (trailing commas, wrapping, import order), and it is cheaper to let the formatter
fix them than to read the report and hand-edit. If `spotlessApply` changed files the references
claim are already clean (the `find` line lists them), report which ones: that is drift in this
skill, not in the project.

Gate: `spotlessCheck` exits 0.

## Phase 6: verify

In skeleton mode omit `testDebugUnitTest`, the XML check and Room schema check.
Run the env check only in monorepos.

```bash
./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue --rerun-tasks --no-daemon \
  > build/verify.log 2>&1; echo "rc=$?"
```

`--continue` runs every gate even when one fails, so one run shows all failures.
`--rerun-tasks` is always on here: the build cache is enabled (`gradle.properties`), so without
it a resumed run reports every gate `UP-TO-DATE` or `FROM-CACHE` and proves nothing. The KSP
row in Fallbacks still applies to these forced builds. `--no-daemon` keeps this run from
leaving a daemon of its own; the daemons phases 2 to 5 started stay until they idle out
(Gradle's default is 3 hours), and that is fine.
Never `./gradlew --stop`: it stops every daemon in the shared `GRADLE_USER_HOME`, a sibling
build's included. Collect the remaining evidence:

```bash
ls app/build/outputs/apk/debug/app-debug.apk
grep -ho 'tests="[0-9]*" skipped="[0-9]*" failures="[0-9]*" errors="[0-9]*"' \
  app/build/test-results/testDebugUnitTest/*.xml
find app/build/generated -name BuildConfig.java -path '*debug*' -exec grep -h API_BASE_URL {} +
find . -name '.env*' -not -path '*/build/*'            # monorepo only
ls app/build/reports/lint-results-debug.html
ls app/schemas/*/1.json                                # Room schema, for the user to commit
grep '^w: ' build/verify.log                             # must print nothing: the seed compiles without Kotlin warnings
```

A Kotlin compiler warning (`w: ...`) in the seed is drift in this skill's code, like a file
`spotlessApply` had to change: report the line.

Measured 2026-10-16 on a cold machine (empty Gradle home): the first full build took about
100 s and pulled roughly 900 MB into `${GRADLE_USER_HOME:-~/.gradle}` plus about 150 MB of SDK
platform 37. A warm rebuild after `clean` took about 5 s.

Two warnings appear on every build and are harmless. The first shows in the logs only as the
summary `Deprecated Gradle features were used in this build, making it incompatible with Gradle
10`; behind it is a single `Configuration.setVisible(boolean)` deprecation (scheduled for
removal in Gradle 11, emitted by a plugin, not by these scripts), visible with
`--warning-mode all --no-configuration-cache` (a configuration-cache hit replays no warnings;
measured 2026-10-21). The second is `Unable to strip ... libandroidx.graphics.path.so, libdatastore_shared_counter.so`
when no NDK is installed. Both are expected: do not run extra commands to look behind the summary,
and do not report them.

Optional, if the user cares about release now: `./gradlew assembleRelease` runs R8 in AGP 9's
strict full mode and is the first place a missing keep rule shows up.

## Fallbacks

| Symptom | Cause | Action |
|---|---|---|
| `checkAarMetadata` ... `compile against version 37 or later` | compileSdk below what the AARs need | check the phase 0 SDK against the AAR minimum (app.md) |
| `Failed to install the following SDK components` or license text | SDK license not accepted | stop; the user runs `sdkmanager --licenses` (accepting a license is theirs to do) |
| `Plugin [id: 'org.jetbrains.kotlin.android'] ...` or `kotlinOptions` unresolved | Kotlin plugin applied on AGP 9 | remove it (dependencies.md) |
| ktlint `function-naming` on a `@Composable` | `.editorconfig` key missing | add it (scaffold.md) |
| `Module with the Main dispatcher is missing` in a test | test touches `viewModelScope` without `setMain` | follow the test in app.md |
| `[ksp] java.lang.ExceptionInInitializerError` in `kspDebugKotlin` (`Could not find installation home path`) | ktlint and KSP2 racing on the `idea.config.path` system property in a fresh daemon | add `systemProp.idea.config.path=some/non/existent/path` to `gradle.properties` (scaffold.md) |
| Hilt `[Dagger/MissingBinding]` | a `@Provides` or `@Binds` is missing or not `@InstallIn` | add it to the feature's module |

On any failing gate: stop, report the phase, the exact error text, and the smallest next action.
Do not report success with a red gate.
