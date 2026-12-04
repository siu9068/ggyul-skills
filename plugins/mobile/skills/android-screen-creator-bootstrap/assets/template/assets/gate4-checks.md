# Gate 3 and Gate 4 recipes

Read at the step that names each section. Gradle runs from `ANDROID_ROOT` (Appendix A names it); the
scripts run from the repo root.

## Running Gradle

```bash
mkdir -p build && ./gradlew <tasks> > build/gate3.log 2>&1; echo "rc=$?"
```

- The exit code comes from `rc=`, the failures from the log tail. A `| tail` would hide the exit code.
- `build/` does not exist in a fresh clone: without the `mkdir -p` the redirect fails before Gradle starts.
- Shell state does not survive between tool calls, so a needed `JAVA_HOME=...` goes on the same command line
  every time (Appendix A "Test convention" says whether this machine needs it).
- Never `./gradlew --stop`. It stops every daemon under this `GRADLE_USER_HOME`, including a build another
  agent is running in parallel. Cleaning up daemons is the orchestrator's job after a wave. A one-off probe
  that must leave no daemon behind runs with `--no-daemon`.
- `spotlessCheck` failing on your own files: `./gradlew spotlessApply`, then the whole chain again.

## When something fails

Root cause before any fix.

1. **Reproduce:** run the exact failing command again and read the whole log. A pass on re-run is a flaky
   finding, not a pass.
2. **Locate:** start from your own diff since the last green run; trace a bad value up to where it is made.
3. **Hypothesise:** one or two causes, each with the one check that would confirm it.
4. **Verify, then fix** at the source, then re-run the original command. A fix that did not clear it is
   reverted before the next one. Three failed fixes in a row means the model of the problem is wrong: stop
   and report what is known.

## Drift scan

```bash
bash .claude/skills/android-screen-creator/scripts/scan-drift.sh <every Kotlin file in the Gate 2 list>
```

From the repo root. The `# scanned N files` line must be non-zero, or the paths were wrong. Fix each finding
or name it in the report; a finding on a line this change did not touch is named, not fixed, unless Gate 1
put it in scope. Then the two greps in `visual-defect-checklist.md` "How to run the check".

## Render ladder

| rung | how | proves |
|---|---|---|
| **R1** project screenshot tests | the screenshot task Appendix A names (Roborazzi `recordRoborazziDebug`, Paparazzi `recordPaparazziDebug`), with the new body's states added, light, dark and large font | the pixels of each state, repeatably |
| **R2** emulator or device | the steps below | the real app, its insets and keyboard; real data only if the backend ran |
| **R3** compiles, previews exist | the build is green and the body and each new leaf have light, dark and font-scale previews; nothing was looked at | that it builds; nothing about appearance |
| **R4** not built | the verify chain did not pass | nothing; the report says exactly that |

### R2 step by step

`adb` and `emulator` live in `$ANDROID_HOME/platform-tools/` and `$ANDROID_HOME/emulator/` when they are not
on PATH. `adb devices` starts an adb server when none runs: check `lsof -nP -iTCP:5037 -sTCP:LISTEN >/dev/null 2>&1` first (exit 0
means one runs), and stop what you started.

1. A device: `adb devices` lists one, or boot an AVD from `emulator -list-avds`
   (`emulator -avd <name> -no-snapshot-save &`, then `adb wait-for-device`, then
   `until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && adb shell pm path android >/dev/null 2>&1; do sleep 2; done`).
2. `./gradlew installDebug`, launch the app, reach the screen. A screen that is not the start destination:
   temporarily set the back stack's initial key to it (never commit that), or reach it through the app's own
   flow. Behind a login with no test account: the screen stays at R3 and the report says why.
3. Light, from `ANDROID_ROOT`: `mkdir -p build/render && adb exec-out screencap -p > build/render/<screen>-light.png`
   (`$TMPDIR` works too; never `/tmp`).
4. Dark: `adb shell cmd uimode night yes`, capture again. With no dark scheme (token source absent, or a
   theme with no `darkColorScheme`) the capture shows light colors: report dark as
   `no dark scheme (token source absent)`, never as seen.
5. Large font: `adb shell settings put system font_scale 2.0`, capture again.
6. Restore: `adb shell cmd uimode night no` and `adb shell settings put system font_scale 1.0`. Stop what you
   started: an emulator you booted (`adb emu kill`), the adb server if none ran before (`adb kill-server`).

**Data.** The debug build talks to the backend Appendix A names. When it cannot run here and the screen is
fed by a mock server or a fake, the rung is R2 only if the report says `R2 (mock data)`; without that note
the claim reads as real data, and it is wrong. A mock server is any local HTTP server on a free port answering
the contract's paths, one body per state, the debug build pointed at it as Appendix A "Data layer" sets the
base URL (the emulator sees the host as `10.0.2.2`); stop it with the emulator.

A screenshot counts only once it was opened and compared with the Gate 2 tree and
`visual-defect-checklist.md`.

## Accessibility check

Name the method in the report, with what it can and cannot prove.

| method | proves | cannot prove |
|---|---|---|
| Compose UI test on the stateless body, when the project has `ui-test-junit4`: `composeTestRule.setContent { <Body>(state, ...) }`, then `onNodeWithText("<title>").assert(SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))`, `onNodeWithContentDescription("<label>").assertExists()`, `onNode(hasClickAction() and hasText("<label>")).assertHeightIsAtLeast(48.dp)` | headings, descriptions, merged rows (`onNode(hasText("a") and hasText("b"))` finds one merged node), target sizes | how TalkBack reads it aloud |
| `composeTestRule.enableAccessibilityChecks()` then `onRoot().tryPerformAccessibilityChecks()`, only when `ui-test-junit4-accessibility` is already declared (otherwise it is a new dependency, a Gate 2 item) | the Accessibility Test Framework's checks: target size, missing labels, contrast | anything the framework does not check |
| R2 `adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml`; sizes in px are dp times `adb shell wm density` / 160 | `content-desc`, text, `clickable`, bounds, so target sizes and labels | headings (not in the dump), merging (merged rows still list their children's text) |
| reading the code: `heading()`, `mergeDescendants`, `contentDescription`, `minimumInteractiveComponentSize`, `heightIn` | that the modifiers are present | anything at runtime; report it as "checked in code, not at runtime" |

200% font scale: the R2 capture at `font_scale 2.0`, or the `@PreviewFontScale` preview at R3 (named as such).
