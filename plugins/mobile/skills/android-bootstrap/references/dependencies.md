# Dependencies: pins and the version catalog

All versions live in `<ANDROID_ROOT>/gradle/libs.versions.toml`. Build scripts reference
`libs.*` only, never a literal version. On 2026-10-21 every pin below was checked against
Maven as the latest stable release and built together on JDK 25.0.5:
`assembleDebug testDebugUnitTest lintDebug spotlessCheck` plus `assembleRelease` green, with
compileSdk 37.2 and Java 25 bytecode.

For a new project, resolve the latest JDK LTS in phase 0. Check the Gradle Java compatibility
matrix and the pinned AGP, Kotlin and D8/R8 support before targeting that major. For the SDK,
use `android sdk list` or `sdkmanager --list --channel=0`. Among stable numeric
`platforms;android-N[.M]` entries, select the highest compatible version by numeric major and
minor. Exclude previews, extensions and release candidates. Confirm stable status against
[Android SDK releases](https://developer.android.com/tools/releases/platforms) if unclear.
If the compatibility ceiling excludes a newer release, name the constraint and the selected
version. If lookup fails, ask before using a confirmed local stable version. Do not label it latest.
Keep the existing project's pins and the coupled plugin set. The table records the tested combination.

## Toolchain

| What | Pin | Why this value |
|---|---|---|
| Gradle wrapper | 9.8.2 | AGP 9.4 needs Gradle 9.6.0 or newer |
| AGP | 9.4.1 | built-in Kotlin, new DSL; Hilt 2.59+ needs AGP 9 |
| Kotlin (compose + serialization plugins) | 2.4.21 | compose compiler plugin version must equal the Kotlin version |
| KSP | 2.3.12 | KSP2 versions no longer carry a Kotlin prefix |
| JDK to run Gradle | phase 0 LTS | tested on JDK 25.0.5 |
| App bytecode (`compileOptions`) | phase 0 JDK major | tested on Java 25, built-in Kotlin's jvmTarget follows it, and D8 and R8 in AGP 9.4.1 accept class file 69 (`assembleRelease` green, no warning, 2026-10-21) |
| compileSdk / targetSdk | phase 0 platform / major | tested on 37.2 / 37 (`platforms;android-37.2`; the 37.2 betas are not); Compose BOM 2026.09, core-ktx 1.19 and Navigation 3 1.2 declare `minCompileSdk=37` |
| minSdk | 24 | navigation3-ui's own minSdk is 24; 23 fails manifest merge |

## Version catalog (write verbatim)

```toml
[versions]
agp = "9.4.1"
kotlin = "2.4.21"
ksp = "2.3.12"
composeBom = "2026.09.00"
activityCompose = "1.13.0"
coreKtx = "1.19.1"
lifecycle = "2.11.0"
navigation3 = "1.2.0"
hilt = "2.60.1"
androidxHilt = "1.4.0"
kotlinxSerialization = "1.12.0"
coroutines = "1.11.0"
retrofit = "3.0.0"
room3 = "3.0.3"
datastore = "1.2.1"
junit = "4.13.2"
turbine = "1.2.1"
spotless = "8.10.4"
ktlint = "1.8.0"

[libraries]
androidx-core-ktx = { module = "androidx.core:core-ktx", version.ref = "coreKtx" }
androidx-activity-compose = { module = "androidx.activity:activity-compose", version.ref = "activityCompose" }
androidx-lifecycle-runtime-compose = { module = "androidx.lifecycle:lifecycle-runtime-compose", version.ref = "lifecycle" }
androidx-lifecycle-viewmodel-navigation3 = { module = "androidx.lifecycle:lifecycle-viewmodel-navigation3", version.ref = "lifecycle" }
androidx-navigation3-runtime = { module = "androidx.navigation3:navigation3-runtime", version.ref = "navigation3" }
androidx-navigation3-ui = { module = "androidx.navigation3:navigation3-ui", version.ref = "navigation3" }
androidx-compose-bom = { module = "androidx.compose:compose-bom", version.ref = "composeBom" }
androidx-compose-ui = { module = "androidx.compose.ui:ui" }
androidx-compose-ui-tooling = { module = "androidx.compose.ui:ui-tooling" }
androidx-compose-ui-tooling-preview = { module = "androidx.compose.ui:ui-tooling-preview" }
androidx-compose-material3 = { module = "androidx.compose.material3:material3" }
hilt-android = { module = "com.google.dagger:hilt-android", version.ref = "hilt" }
hilt-compiler = { module = "com.google.dagger:hilt-compiler", version.ref = "hilt" }
androidx-hilt-lifecycle-viewmodel-compose = { module = "androidx.hilt:hilt-lifecycle-viewmodel-compose", version.ref = "androidxHilt" }
kotlinx-serialization-json = { module = "org.jetbrains.kotlinx:kotlinx-serialization-json", version.ref = "kotlinxSerialization" }
kotlinx-coroutines-test = { module = "org.jetbrains.kotlinx:kotlinx-coroutines-test", version.ref = "coroutines" }
retrofit = { module = "com.squareup.retrofit2:retrofit", version.ref = "retrofit" }
retrofit-kotlinx-serialization = { module = "com.squareup.retrofit2:converter-kotlinx-serialization", version.ref = "retrofit" }
androidx-room3-runtime = { module = "androidx.room3:room3-runtime", version.ref = "room3" }
androidx-room3-compiler = { module = "androidx.room3:room3-compiler", version.ref = "room3" }
androidx-datastore-preferences = { module = "androidx.datastore:datastore-preferences", version.ref = "datastore" }
junit = { module = "junit:junit", version.ref = "junit" }
turbine = { module = "app.cash.turbine:turbine", version.ref = "turbine" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
kotlin-compose = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
hilt = { id = "com.google.dagger.hilt.android", version.ref = "hilt" }
room3 = { id = "androidx.room3", version.ref = "room3" }
spotless = { id = "com.diffplug.spotless", version.ref = "spotless" }
```

## Coupling rules (read before any bump)

- **No `org.jetbrains.kotlin.android` plugin, no `kotlinOptions`, no kapt.** AGP 9 compiles
  Kotlin itself. Applying `kotlin-android` fails the build; `kotlinOptions` is gone (use
  `kotlin { compilerOptions { } }` if you ever need it; jvmTarget follows
  `compileOptions.targetCompatibility`). Annotation processing is KSP only. Do not add
  `android.builtInKotlin=false` or `android.newDsl=false` to `gradle.properties`: they are
  migration escape hatches that AGP 10 removes.
- **Declare the Kotlin plugins at the root with `apply false`.** AGP 9.4.1's POM pulls KGP
  2.2.10. The root `alias(libs.plugins.kotlin.compose) apply false` is what lifts the build
  classpath to 2.4.21 (and KSP to 2.3.12). Without it the compose plugin and the compiler
  disagree.
- **compileSdk follows the AARs, not the other way round.** Measured 2026-10-16: compileSdk 36
  fails `checkAarMetadata` with `Dependency 'androidx.compose.animation:animation-core-android:1.12.1'
  requires ... compile against version 37 or later`. A BOM bump can raise this floor again.
- **Hilt artifact name.** KSP uses `com.google.dagger:hilt-compiler`. Hilt's docs also mention
  `hilt-android-compiler`; that is the old kapt-era name, do not use it with KSP.
- **Checking for newer pins** (only when the user asks): AGP's maven-metadata `<release>` tag
  points at alphas (it showed `9.5.0-alpha10`), so filter to purely numeric versions.

## Deliberately not installed

| Not added | House choice instead | Why |
|---|---|---|
| `org.jetbrains.kotlin.android`, kapt | AGP 9 built-in Kotlin, KSP | breaks AGP 9 |
| Navigation Compose 2.x | Navigation 3 | stable since 2025-11, type-safe back stack you own |
| Koin, manual DI containers | Hilt | Google's documented recommendation for Android-only apps |
| Ktor client, OkHttp logging, Gson, Moshi | Retrofit 3 + kotlinx.serialization | one HTTP stack; Ktor is for a later KMP move |
| MockK, Mockito | hand-written fakes | fakes keep tests honest; add MockK only when a fake is impractical |
| detekt | ktlint via Spotless + Android lint | detekt 1.x targets Kotlin 2.0, 2.x is still alpha |
| SQLDelight, Realm, ObjectBox | Room 3 | Jetpack's SQLite layer; its KSP processor checks every query at compile time |
| Room 2.8 (`androidx.room`) | Room 3.0.3 (`androidx.room3`) | Room 3 is the current stable line; 2.x lives on in its own package for existing code. Room 3 is KSP and coroutines only, which the seed already is |
| `sqlite-bundled` (`BundledSQLiteDriver`) | platform `AndroidSQLiteDriver` | Room 3's Android builder uses it when no `setDriver` is called, and `room3-runtime` already brings `sqlite-framework`; the bundled driver adds a native SQLite per ABI, worth it only for KMP or a newer SQLite than the device's |
| SharedPreferences | Preferences DataStore | Jetpack's documented replacement: async, no blocking reads on the main thread |
| secrets-gradle-plugin | Gradle property + root `.env` (config-env.md) | unmaintained since 2022, and anything in an APK is extractable anyway |
| build-logic convention plugins | single `:app` module | introduce when a second Android module appears |
| daemon JVM criteria (`gradle/gradle-daemon-jvm.properties`) | phase 0 `--jdk-home` + `JAVA_HOME=` prefix | measured 2026-10-21: `updateDaemonJvm --jvm-version=25` fails with `Toolchain download repositories have not been configured` (it needs the foojay plugin), and a hand-written `toolchainVersion=25` with `JAVA_HOME` at JDK 21 fails with `No defined toolchain download url` because Gradle's macOS auto-detection asks `java_home`, which does not see Homebrew JDKs |
