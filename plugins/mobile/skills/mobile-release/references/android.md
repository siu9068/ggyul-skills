# Android: channels (phase 0) and the build file edit (phase 2)

Edits the application module's build file (`build.gradle.kts` or `build.gradle`, an existing file: edit
it in place, never rewrite it) and may add string overrides. Placeholders: `<App Name>` (the
`app_name` string), `<DEV_HOST>`, `<STAGING_HOST>` (bare hosts from phase 0, or the `.invalid`
placeholders), `<FIELD>` (the host build setting, e.g. `API_BASE_URL`), `<n>` (the existing versionCode).

Contents: Channels, Why build types when creating, The edit (Kotlin DSL), The edit (Groovy), String
overrides, Gate, Idempotency. Keystores are already ignored by the `.gitignore` lines `render.sh` wrote.

## Channels

Staging is optional (SKILL.md phase 0 step 5, off by default). Without it, read every staging part of
this file as absent: map and create only dev and prod, add no `staging` build type, flavor or string
override, and skip `<STAGING_HOST>`. An existing staging-like flavor then stays unmapped and unchanged, and
the "no staging-like one" row asks nothing.

Read the module's `productFlavors`, `buildTypes`, `applicationId` and suffixes. A Gradle variant is a
flavor plus a build type, named `<flavor><BuildType>` (`devRelease`); without flavors it is the build type
alone (`release`). Each channel needs a release-like variant (not debuggable: a debug build is signed
with each machine's own debug key and cannot update over itself on a tester's phone) and its own
application id (applicationId plus the flavor and build type suffixes).

| The app has | dev, staging | prod | This run adds |
|---|---|---|---|
| no product flavors | build types `dev`, `staging` | `release` | the two build types (below) |
| one flavor dimension whose flavors name environments, each with its own id | `<dev flavor>Release`, `<staging flavor>Release` | `<prod flavor>Release` | signing and versionCode only |
| environment flavors but no staging-like one (only `dev` and `prod`) | ask: map staging onto another flavor, or add a `staging` flavor copied from the dev flavor with its own suffix and host | `<prod flavor>Release` | that flavor, if the user agrees |
| flavors that are not environments (`free`/`paid`, brands) | ask which flavor ships, then build types `dev`, `staging`: `<flavor>Dev`, `<flavor>Staging` | `<flavor>Release` | the two build types |
| two or more flavor dimensions, or a release build type with another name | ask | ask | as agreed |

Environment names: dev, develop, development; staging, stage, qa, test, beta, preprod; prod, production,
live, store, release. A flavor maps onto a channel only when its name is one of these and its id is its
own; two flavors that could both be staging (`qa` and `stage`) is a question, not a choice. A mapped
flavor keeps its own host, name and suffix: report them, don't change them.

The host setting is a `buildConfigField` of type String whose name says URL, HOST, ENDPOINT, SERVER or
BACKEND (`detect.sh` lists them) and that the release variant sets. Record its name as
`ANDROID_API_FIELD`; none, leave it empty (the lanes then skip the host check and the report says so).
Hosts set some other way (a properties file, a `resValue`, a Kotlin constant) count as none: do not
rewire them.

## Why build types, not product flavors, when creating

Measured on AGP 9.4 with an app that had no flavors: adding an `env` flavor dimension renames the tasks
the repo already depends on. `testDebugUnitTest` fails as ambiguous (`testDevDebugUnitTest`, ...) and
`lintDebug` disappears, so the project's own verify commands break. Extra build types keep
`assembleDebug`, `testDebugUnitTest` and `lintDebug` as they are and add `assembleDev`, `assembleStaging`.
An app that already has flavors already lives with that; `verify.sh` then runs the aggregates `test`
and `lint`.

What that costs, so the report can say it plainly:
- Created `dev` and `staging` are release-like: R8 and `lintVital<Variant>` run on every nightly, and a
  fatal lint issue fails the build. There is no debuggable build against the dev server.
- They do not get a debug source set's cleartext exception, so their hosts must be HTTPS.
- AGP 9 creates unit tests only for the tested build type: `testDevUnitTest` does not exist. Expected.

## The edit (Kotlin DSL)

Keep everything else byte for byte. The `// ...` lines stand for existing code.

**1. After the `plugins { }` block** (after any top-level `val` the file already declares there), add:

```kotlin

// Release signing (mobile-release). CI and local release runs pass these in the environment; nothing
// secret is in the repo. Without ANDROID_KEYSTORE_PATH the channel builds come out unsigned (or signed the
// way they were before), so a plain release build still works on any machine.
val uploadKeystore = providers.environmentVariable("ANDROID_KEYSTORE_PATH").orNull
val ciVersionCode = providers.gradleProperty("versionCode").orNull?.toInt()
```

**2. versionCode.** `versionCode = <n>` becomes `versionCode = ciVersionCode ?: <n>`. A computed value
keeps its expression as the fallback (`ciVersionCode ?: (<expression>)`). A flavor the channels use that
sets its own versionCode gets the same change, since it wins over `defaultConfig`.

**3. signingConfigs.** Add the `upload` config inside the existing `signingConfigs { }` (create the
block before `buildTypes { }` if there is none), leaving the others as they are:

```kotlin
    signingConfigs {
        // ...
        if (uploadKeystore != null) {
            create("upload") {
                storeFile = file(uploadKeystore)
                storePassword = providers.environmentVariable("ANDROID_KEYSTORE_PASSWORD").get()
                keyAlias = providers.environmentVariable("ANDROID_KEY_ALIAS").get()
                keyPassword = providers.environmentVariable("ANDROID_KEY_PASSWORD").get()
            }
        }
    }
```

**4. The release build type.** With no `signingConfig` line, add
`signingConfig = signingConfigs.findByName("upload")` as its last line. With one (the user's own, e.g.
from `keystore.properties`), replace that line so the environment wins and the old behaviour stays
otherwise:

```kotlin
            signingConfig = if (uploadKeystore != null) signingConfigs.getByName("upload") else <their expression>
```

A build type's signing config wins over a flavor's, so this covers mapped flavors too.

**5. Created build types**, only when the channel table says so: add them **after** the `release` block
(`initWith` copies the state at the time it runs, signing included):

```kotlin
        create("dev") {
            initWith(getByName("release"))
            applicationIdSuffix = ".dev"
            versionNameSuffix = "-dev"
            matchingFallbacks += "release"
            buildConfigField("String", "<FIELD>", "\"https://<DEV_HOST>/\"")
        }
        create("staging") {
            initWith(getByName("release"))
            applicationIdSuffix = ".staging"
            versionNameSuffix = "-staging"
            matchingFallbacks += "release"
            buildConfigField("String", "<FIELD>", "\"https://<STAGING_HOST>/\"")
        }
```

Write the host value in the same shape as the release one (trailing slash, a `/v1` path). No `<FIELD>`:
leave the `buildConfigField` lines out. An app made by `mobile:android-bootstrap` builds its URL from
`apiBaseUrlOverride` (`-PapiBaseUrl`): follow its release block instead, `val url = apiBaseUrlOverride ?:
"https://<DEV_HOST>/"` then `buildConfigField("String", "API_BASE_URL", "\"$url\"")`, and set its
release block's placeholder host to the prod host when phase 0 got one (delete its `// Placeholder host`
comment then). `-PapiBaseUrl` then overrides every build type in that Gradle call, which is why the
lanes build one channel per call; keep that in mind before building several variants at once by hand.

Why each piece is shaped this way:
- **Env, not a properties file.** One source for CI and local release runs; RELEASE.md shows the
  local command. `providers.environmentVariable` is a configuration-cache input, so changing a value
  invalidates the cache instead of reusing a stale signing config (measured).
- **Unsigned without the key, not a failure.** Any machine without the key keeps building. The lanes
  catch the unsigned case instead: AGP names an unsigned APK `*-unsigned.apk`, and the `play` lane asks
  `jarsigner` because an unsigned AAB keeps its name.
- **`.get()` on the passwords.** With the path set but a password missing, configuration fails with
  Gradle's own "environment variable ... has no value", which names the variable.
- **One upload key for all three.** The channels have their own application ids, so any key works,
  but it must be the same key every night or testers cannot install over the previous build.
- **`matchingFallbacks += "release"`.** Not needed with only Maven dependencies; the first local
  library module would otherwise fail with "No matching variant ... BuildTypeAttr 'dev'".
- **`versionCode` from `-PversionCode`.** The lanes pass epoch minutes. AGP's own
  `android.injected.version.code` is not reliable on recent Gradle, so do not use it.

When spotless or ktlint covers `*.gradle.kts` (the baseline ran it), the file must stay clean: 4-space
indent, no trailing whitespace, double quotes.

## The edit (Groovy)

The same five steps, measured on AGP 9.4 with a hand-made Groovy app (flavors `dev`/`qa`/`prod`, release
signing from `keystore.properties`):

```groovy
// after plugins { } and after any top-level def the file already has there (keystoreProperties loading),
// with the same comment as the Kotlin step 1
def uploadKeystore = providers.environmentVariable("ANDROID_KEYSTORE_PATH").orNull
def ciVersionCode = providers.gradleProperty("versionCode").orNull?.toInteger()

android {
    defaultConfig {
        versionCode ciVersionCode ?: 12
    }
    signingConfigs {
        // ... existing configs unchanged ...
        if (uploadKeystore != null) {
            upload {
                storeFile file(uploadKeystore)
                storePassword providers.environmentVariable("ANDROID_KEYSTORE_PASSWORD").get()
                keyAlias providers.environmentVariable("ANDROID_KEY_ALIAS").get()
                keyPassword providers.environmentVariable("ANDROID_KEY_PASSWORD").get()
            }
        }
    }
    buildTypes {
        release {
            // ...
            if (uploadKeystore != null) {
                signingConfig = signingConfigs.upload
            } else if (keystorePropertiesFile.exists()) {
                signingConfig signingConfigs.release   // the repo's own line, left as it was
            }
        }
        dev {   // only when created
            initWith release
            applicationIdSuffix ".dev"
            versionNameSuffix "-dev"
            matchingFallbacks = ["release"]
            buildConfigField "String", "<FIELD>", "\"https://<DEV_HOST>/\""
        }
    }
}
```

Write the added signing line as an assignment (`signingConfig = ...`): the space form works but adds a
Gradle 10 removal warning. Leave the repo's own lines in whatever form they are. Measured: with only
`keystore.properties` the release variant keeps its own config, with the environment set `upload` wins,
with neither the build is unsigned.

## String overrides

Only for build types this run created, and only when the launcher label is the `app_name` string:
`<module>/src/dev/res/values/strings.xml`:

```xml
<resources>
    <string name="app_name"><App Name> Dev</string>
</resources>
```

`src/staging/res/values/strings.xml` the same with `<App Name> Staging`. A build-type source set
overrides `main` cleanly. Do not use `resValue`: AGP 9 needs `buildFeatures.resValues = true` for it
and fails at configuration without it. Flavors that set their own `app_name` would lose it to a
build-type override: skip the overrides then, and report that dev and staging show the flavor's name.

## Gate

`bash <this skill>/scripts/verify.sh <ROOT> android`. It runs the baseline's checks (what passed must
still pass), then builds the nightly APKs (dev, and staging when there is one) and the prod AAB with `-PversionCode=4242`, signed
with a throwaway key it creates and deletes, checks each APK's application id, versionCode and signer
(found through the `output-metadata.json` AGP writes beside it, so no file naming is assumed), the AAB's
signer, each channel's `<FIELD>` is https when there is one, and that the staging variant (dev without staging) without the
variables still builds unsigned. A style check that passed in the baseline and now fails means the edit
is not clean: run its apply task once (`spotlessApply`, `ktlintFormat`) and re-run the gate.

## Idempotency

`ANDROID_KEYSTORE_PATH` already in the build file: this phase ran before. Check each step separately
and add only what is missing. A created `dev` or `staging` block that differs from the above (another
suffix) is the user's: leave it and report the difference. The host lines are the exception: they
hold the phase 0 hosts, so a new host from the user replaces the old one, and the report lists both.
