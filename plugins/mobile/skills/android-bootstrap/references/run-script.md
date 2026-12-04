# `scripts/run.sh`: build, install and launch in one command

Phase 3 installs it, phase 6 checks it. Paths are relative to `ANDROID_ROOT`.

## Install (phase 3)

```bash
mkdir -p scripts
cp <this skill>/assets/run.sh scripts/run.sh
chmod +x scripts/run.sh
```

Copy it with the shell, never retype it. The file has no placeholders: it reads the
applicationId from `app/build.gradle.kts`, the SDK from `local.properties`, and the API URL from
the generated `BuildConfig`, so the same bytes work standalone and in the monorepo. An existing
`scripts/run.sh` that differs is the user's: leave it and report the difference.

## What it does

1. **JDK.** Phase 0's `jdk25` function: `JAVA_HOME` if it is 25, `java_home -v 25`, Homebrew
   `openjdk@25`, then `java` on PATH. No JDK 25 (a set `JAVA_HOME` at 21 or 17 does not count):
   it stops and prints `brew install openjdk@25`, it never installs one.
2. **SDK.** `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `sdk.dir` in `local.properties`, then
   `~/Library/Android/sdk`. `adb` and `emulator` are called by path, so neither needs to be on PATH.
3. **Device.** `ANDROID_SERIAL` if set, else the first connected device, else it boots an AVD:
   the name given as `$1` or `AVD`, otherwise the first from `emulator -list-avds`. It picks a free
   even port, so the serial is known up front, and waits for `sys.boot_completed` (5 minute cap,
   `build/emulator.log`). No AVD at all: it stops and says to create one in Device Manager.
4. **Install.** `./gradlew installDebug` with `ANDROID_SERIAL` set, so only that device gets the
   APK (`build/run-install.log`, tail printed on failure).
5. **Backend hint.** Warns, without failing, when nothing on this machine answers
   `API_BASE_URL` + `ping` with `10.0.2.2` read as `localhost`: the app would show Offline.
6. **Launch.** Resolves the launcher activity with `cmd package resolve-activity` and starts it,
   so a renamed `MainActivity` still works.

On a physical device it prints the `adb reverse` hint from config-env.md instead of scripting it.

Measured 2026-10-21 on AVD `Medium_Phone_API_36.0` (emulator 36.1.9, warm Gradle): cold boot,
install and launch took 30 s and the seed screen showed Online against a running backend; with
the emulator already up it skipped the boot; with the backend stopped it printed the warning and
still launched.

## Verify (phase 6)

```bash
test -x scripts/run.sh && bash -n scripts/run.sh; echo "rc=$?"
```

Phase 6 does not launch it: that boots an emulator, which the `Plan:` line does not list. Run
`scripts/run.sh` when the user asks to see the app, and if the run booted the emulator
(`Booting <avd> as <serial>` in its output) stop it with `adb -s <serial> emu kill` before the
report. Report the row as `executable, bash -n clean, not launched`, or `launched on <serial>`
when it ran.

In the monorepo, suggest a root script in the report rather than writing one (SKILL.md, Stay
inside `ANDROID_ROOT`): `"android": "bash apps/mobile/android/scripts/run.sh"`.
