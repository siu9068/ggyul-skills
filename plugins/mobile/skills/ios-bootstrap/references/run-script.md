# `scripts/run.sh`: build, install and launch in one command

Phase 3 installs it beside `scripts/sync-env.sh`; phase 4 runs it as the last rung of the full
ladder. Paths are relative to `IOS_ROOT`.

## Install (phase 3)

```bash
cp <this skill>/assets/run.sh scripts/run.sh
chmod +x scripts/run.sh
```

Copy it with the shell, never retype it. The file has no placeholders: it reads PRODUCT from
`project.yml`'s `name:` (the scheme and the `.app` share it), and the bundle id and
`API_BASE_URL` from the built `Info.plist`, so the same bytes work standalone and in the monorepo.
An existing `scripts/run.sh` that differs is the user's: leave it and report the difference.

## What it does

1. **Xcode.** Keeps a set `DEVELOPER_DIR`; when `xcode-select` points at the Command Line Tools
   it exports `/Applications/Xcode.app/Contents/Developer` (phase 0's rule), so nobody has to.
2. **Project.** Runs `scripts/sync-env.sh` so a changed `API_PORT` lands without a second step,
   but only while `Config/Local.xcconfig` is missing or its `API_BASE_URL` is sync-env's own
   `http:/$()/localhost:<port>` line. Any other value is a hand-set device URL (project.md,
   `Config/Info-Debug.plist`): it is kept, and the script says so. Then `xcodegen generate`, only
   when the `.xcodeproj` is missing or older than `project.yml`.
3. **Simulator.** `SIM_UDID` if set; else the device named in `$1`; else an already booted
   iPhone; else an iPhone by testing.md's pick (step 4: first listed on the newest runtime at or
   above the deployment target). Every pick except `SIM_UDID` reads the deployment target from
   `project.yml` and skips older runtimes, so a booted iOS 17 device next to an iOS 18 target is
   passed over instead of failing at install. It boots
   with `simctl bootstatus -b` (testing.md, "Boot first") and opens Simulator.app unless
   `NO_SIMULATOR_WINDOW=1`; a headless session simply gets no window.
4. **Build.** `xcodebuild build` for that UDID into `.build/DerivedData` with
   `CODE_SIGNING_ALLOWED=NO` (`.build/run-build.log`, tail printed on failure).
5. **Backend hint.** Warns, without failing, when nothing answers `API_BASE_URL` + `/ping`: the
   app would show Unreachable.
6. **Launch.** `simctl install`, then `simctl launch` with the bundle id read from the bundle.

Measured 2026-10-21 on Xcode 26.5, iOS 26.5, iPhone 17: boot, build, install and launch took
27 s and the seed screen showed Online against a running backend; a booted simulator was
reused, a named device resolved, an unknown name stopped with the `simctl list` hint, and with
the backend stopped it printed the warning and still launched. Re-measured 2026-10-21 on
Xcode 27.1, iOS 27.1, iPhone Duo: cold DerivedData and a shut-down simulator took 19 s to the
`Launched` line; `"iPhone 17"` resolved to the iOS 27.0 device, an unknown name stopped with
the hint, and with no argument the booted iPhone was reused.

## Verify (phase 4)

Full ladder: step 5 in testing.md runs it on the simulator step 4 booted, with
`NO_SIMULATOR_WINDOW=1` so the check opens no window the shutdown at the end would leave behind. Reduced ladder (no runtime): `bash -n scripts/run.sh` only, and the
report says the launch did not run.

In the monorepo, suggest a root script in the report rather than writing one:
`"ios": "bash apps/mobile/ios/scripts/run.sh"`.
