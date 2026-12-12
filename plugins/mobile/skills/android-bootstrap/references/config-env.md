# Config and env: one env file, at the repo root

The house rule across every bootstrap skill: **one `.env` per repo, at the repo root.** This
skill keeps it and adds **no new keys**. Never create `.env`, `.env.local` or any `.env*`
under `ANDROID_ROOT`, and never append to the root `.env.example`.

## Where the API URL comes from

| Build | `BuildConfig.API_BASE_URL` |
|---|---|
| debug | `http://10.0.2.2:<API_PORT>/` |
| release | `https://api.example.invalid/` placeholder |
| either, with `-PapiBaseUrl=https://host/` | that value |

`API_PORT` is read by `app/build.gradle.kts` from the repo root: `.env` first, then
`.env.example`, then the house default `9999` (the same default `nestjs-bootstrap` and
`fastapi-bootstrap` use). In the standalone layout there is usually no `.env` at all; the
fallback chain is what keeps that build green, so do not turn a missing file into an error.

Why derive instead of adding `ANDROID_API_BASE_URL`: the only fact the app needs from the repo
is which port the API listens on, and `API_PORT` already states it. A second key holding the
same number drifts the first time someone changes the port in one place. The host part is not
configuration at all, it is a property of the Android emulator: `10.0.2.2` is the emulator's
alias for the host machine's loopback. `localhost` inside the emulator is the emulator itself.

The file is read with `providers.fileContents`, which registers it as a configuration-cache
input: editing `API_PORT` in the root `.env` invalidates the cache on the next build. A plain
`File.readText()` would also work today but is the pattern Gradle flags for isolated projects.

Release has no real default on purpose. The placeholder uses the reserved `.invalid` TLD so
it can never resolve to someone else's server; the report must say release needs
`-PapiBaseUrl=...` (from CI) before it is shippable.

**Nothing in `BuildConfig` is secret.** Anything compiled into an APK can be read back out of
it. API keys that must stay private belong on the server, not in this file or a Gradle
property.

## Physical device

A phone on USB cannot reach `10.0.2.2`. Use `adb reverse tcp:<API_PORT> tcp:<API_PORT>` and
build with `-PapiBaseUrl=http://localhost:<API_PORT>/`; the debug network config below
already allows cleartext to `localhost`. Mention this in the report, do not script it.

## Cleartext HTTP, debug only

Android blocks cleartext HTTP by default since API 28, and the local backend speaks plain HTTP.
Allow it for the two dev hosts in the debug source set only, so release stays HTTPS-only.

### `app/src/debug/AndroidManifest.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:networkSecurityConfig="@xml/network_security_config" />
</manifest>
```

### `app/src/debug/res/xml/network_security_config.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">10.0.2.2</domain>
        <domain includeSubdomains="false">localhost</domain>
    </domain-config>
</network-security-config>
```

Do not use `<debug-overrides>` for this: it only changes trust anchors and cannot permit
cleartext. Do not set `android:usesCleartextTraffic="true"` in the main manifest: that opens
every host in release too.

## Gate

After `assembleDebug`:

```bash
find app/build/generated -name BuildConfig.java -path '*debug*' -exec grep -h API_BASE_URL {} +
```

prints `http://10.0.2.2:<API_PORT>/` with the port from the root `.env` (or 9999). In a monorepo only,
`find . -name '.env*' -not -path '*/build/*'` run inside `ANDROID_ROOT` prints nothing.
