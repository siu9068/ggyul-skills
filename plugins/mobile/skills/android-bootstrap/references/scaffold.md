# Phases 1 and 2: Gradle wrapper and build scaffold

Every path here is relative to `ANDROID_ROOT` unless it says "repo root".

## Phase 1: wrapper

```bash
bash <this skill>/scripts/gradle-wrapper.sh <ANDROID_ROOT> 9.8.2
```

The script downloads the official distribution, checks its sha256 against
`services.gradle.org`, runs that distribution's `gradle wrapper` task with
`--gradle-distribution-sha256-sum`, then checks the generated `gradle-wrapper.jar` against the
published wrapper checksum. It reuses a 9.8.2 distribution already unpacked under
`${GRADLE_USER_HOME:-~/.gradle}/wrapper/dists` instead of downloading it again. That copy has no
zip left to hash, so its last line says it was reused, not re-hashed: the trust then rests on
the published checksum the wrapper pins, which Gradle checks on every fresh download. Quote that
line in the report as it is.

Three things it encodes, each measured 2026-10-16:

- **Run it before writing any build script.** `gradle wrapper` configures the project, so a
  half-written `build.gradle.kts` makes wrapper generation fail for an unrelated reason.
- **Gradle 9 will not run in a directory without a settings file** (`Directory '...' does not
  contain a Gradle build.`). The script touches an empty `settings.gradle.kts` first; phase 2
  overwrites it.
- **Never copy `gradle-wrapper.jar` from the `gradle/gradle` GitHub tag.** That jar has a
  different sha256 from the published wrapper checksum, so wrapper validation in CI rejects it.
  The jar must come from the distribution's own `gradle wrapper` task.

Gate: `./gradlew --version` prints `Gradle 9.8.2`, and
`gradle/wrapper/gradle-wrapper.properties` contains `distributionSha256Sum=`.

## Phase 2: build scaffold

### `settings.gradle.kts`

```kotlin
pluginManagement {
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "<RootProjectName>"
include(":app")
```

`<RootProjectName>` is the app name lowercased, each run of non-alphanumerics turned into one
`-`, with no `-` at either end, followed by `-android` in the monorepo (`Acme Shop` gives
`acme-shop-android`, `My  App!` gives `my-app-android`) or alone in standalone mode
(`acme-shop`). It never comes from the checkout directory, which differs between clones
and worktrees. Android Studio shows it as the project name.

`FAIL_ON_PROJECT_REPOS` keeps repositories in one place; a module that declares its own fails
loudly instead of silently resolving from somewhere else.

### `build.gradle.kts` (root)

```kotlin
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.kotlin.serialization) apply false
    alias(libs.plugins.ksp) apply false
    alias(libs.plugins.hilt) apply false
    alias(libs.plugins.room3) apply false
    alias(libs.plugins.spotless)
}

spotless {
    kotlin {
        target(
            fileTree(".") {
                include("**/*.kt")
                exclude("**/build/**")
            }
        )
        ktlint(libs.versions.ktlint.get())
    }
    kotlinGradle {
        target(
            fileTree(".") {
                include("**/*.gradle.kts")
                exclude("**/build/**")
            }
        )
        ktlint(libs.versions.ktlint.get())
    }
}
```

The `apply false` Kotlin plugins are not decoration: they lift KGP on the build classpath to
the catalog's Kotlin version (dependencies.md, coupling rules). The `fileTree` with `exclude`
keeps Spotless out of `build/` entirely. A plain `target("**/*.kt")` plus `targetExclude` still
walks `build/` and filters afterwards, so under `--rerun-tasks` with parallel builds it races
`mergeDebugResources` and can fail with `AccessDeniedException` (found by the 2026-10-17
behavior eval).

### `gradle/libs.versions.toml`

Write the catalog from `references/dependencies.md` verbatim.

### `gradle.properties`

```properties
org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
org.gradle.configuration-cache=true
kotlin.code.style=official
systemProp.idea.config.path=some/non/existent/path
```

Configuration cache is the recommended mode on Gradle 9 but not the default, so it is set
explicitly. Measured green with AGP, Hilt, KSP and Spotless together.

The `idea.config.path` line is not decoration. ktlint (inside Spotless) sets that JVM-wide
property while it runs and clears it afterwards when it found none; KSP2 sets it only when it
is missing. When the two run in parallel in a fresh Gradle daemon, KSP can read it after ktlint
cleared it and `kspDebugKotlin` fails with `[ksp] java.lang.ExceptionInInitializerError`
(`Could not find installation home path`). Pre-setting it to the value kotlinc itself uses
removes the race: measured 2026-10-17, 5 of 12 fresh-daemon `--rerun-tasks` builds failed
without it, 0 of 14 with it (upstream: google/ksp#3057).

### `.editorconfig`

```ini
root = true

[*.{kt,kts}]
ktlint_code_style = android_studio
ktlint_function_naming_ignore_when_annotated_with = Composable
```

Without the second key ktlint's `function-naming` rule rejects every `@Composable` function,
because Compose functions are PascalCase by convention.

### `.gitignore` (in `ANDROID_ROOT`)

```gitignore
.gradle/
.kotlin/
build/
local.properties
.idea/
*.iml
captures/
.cxx/
.externalNativeBuild/
```

`.kotlin/` is created by every Kotlin 2.x build (measured); missing it is the usual first
noisy `git status`. In the monorepo layout this file sits in `apps/mobile/android/` and
applies only there; the repo root `.gitignore` is not touched. Standalone, `ANDROID_ROOT` is the
repo root: append the lines it lacks to the existing root `.gitignore` and never replace it.
Phase 1 writes this file before the wrapper runs, so the `.gradle/` the wrapper leaves,
`build/` and every log are ignored from the moment they exist. In phase 2 it is only checked
for missing lines, like the other build files below.

### `local.properties`

```properties
sdk.dir=<absolute SDK path found in phase 0>
```

Machine-specific and gitignored. Android Studio rewrites it; that is fine. Do not put app
configuration here (config-env.md).

Create the empty `app/` directory now (`mkdir -p app`). `settings.gradle.kts` already
includes `:app`, and Gradle refuses to configure a project whose directory does not exist
(`Configuring project ':app' without an existing directory is not allowed`, measured
2026-10-16); phase 3 fills it.

Gate: `./gradlew help` exits 0 (settings, catalog and root plugins all resolve).

## Idempotency

- Wrapper present: the script re-checks the jar against the published checksum, prints
  `skipped` and exits 0 (a mismatch exits 1: report it, do not regenerate over it).
- An empty `settings.gradle.kts` is the placeholder phase 1 left; treat it as missing.
- `settings.gradle.kts`, `gradle/libs.versions.toml`, `.gitignore`, `gradle.properties`,
  `.editorconfig`: if one exists, compare it to the content here. Identical or a superset
  (extra catalog entries, extra ignore lines): leave it. Missing a line this convention needs:
  add only that line. Never rewrite one wholesale, a resumed run must not delete modules or
  libraries someone added after the first run. A catalog key that exists with a different
  pinned value (`agp = "9.3.0"`) is a pin conflict: report it and stop, never add a second
  line with the same key.
- What "add only that line" means per file:
  - `.gitignore`: append the missing lines at the end.
  - `gradle.properties`: add the missing keys. A key already set to another value
    (`org.gradle.jvmargs=-Xmx2g`) is the user's tuning: keep it and report it. The one key
    whose absence breaks the build is `systemProp.idea.config.path`; any value of it works.
  - `.editorconfig`: add the missing keys under the existing `[*.{kt,kts}]` section, or append
    that section if there is none.
  - `settings.gradle.kts`: put a missing repository, `include(":app")` or `rootProject.name`
    inside the block it belongs to, never at the end of the file. A file with no
    `pluginManagement` or `dependencyResolutionManagement` block, or with a `repositoriesMode`
    other than `FAIL_ON_PROJECT_REPOS`, is built differently: report the difference and stop,
    like a pin conflict.
- Root `build.gradle.kts` and `local.properties`: if one exists and differs, leave it and report
  the difference (SKILL.md, Idempotent).
