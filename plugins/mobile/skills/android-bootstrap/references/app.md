# Phases 3 and 4: app module and the seed slice

Contents: Phase 3 (`app/build.gradle.kts`, proguard, manifest, strings), Phase 4 (`App`,
`MainActivity`, `status/` API, entity, DAO, repository, module, ViewModel, screen,
`di/NetworkModule`, `data/AppDatabase`, `di/StorageModule`, the ViewModel test), Idempotency.

Placeholders: `<applicationId>` (also the Kotlin package and `namespace`), `<pkg-path>` (the
same with `/` for `.`), `<App Name>` (display name), `<REPO_ROOT_REL>` (path from
`ANDROID_ROOT` to the repo root: `../../..` for `apps/mobile/android`, `.` standalone), and
`<RootProjectName>` in scaffold.md's `settings.gradle.kts` (derived from the app name there).
Sources go under `app/src/main/kotlin/<pkg-path>/`, tests under `app/src/test/kotlin/<pkg-path>/`.
Each `###` heading names the file its first code block writes. A heading that starts with
`app/` is relative to `ANDROID_ROOT`; any other (`App.kt`, `status/StatusApi.kt`,
`di/NetworkModule.kt`) is relative to `app/src/main/kotlin/<pkg-path>/`. The skeleton
`MainActivity.kt` at the end of this page has its own heading and is written only in skeleton
mode.

The code below is already ktlint-clean under the `.editorconfig` from scaffold.md. Write it
as is; `spotlessApply` in phase 5 should then change nothing.

## Phase 3: app module

Use the confirmed phase 0 values for `<JDK_MAJOR>`, `<SDK_MAJOR>` and `<SDK_MINOR>`.
For a major-only SDK omit the whole `{ minorApiLevel = ... }` block.

### `app/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
    alias(libs.plugins.hilt)
    alias(libs.plugins.room3)
}

// The one env file lives at the repo root (config-env.md). Only API_PORT is read from it:
// digits only, optional quotes, `export` and a trailing comment allowed, last line wins.
val repoRoot = rootProject.layout.projectDirectory.dir("<REPO_ROOT_REL>")
val apiPortLine = Regex("""^\s*(?:export\s+)?API_PORT\s*=\s*["']?(\d{1,5})["']?\s*(?:#.*)?$""")
val apiPort =
    listOf(".env", ".env.example").firstNotNullOfOrNull { name ->
        providers
            .fileContents(repoRoot.file(name))
            .asText.orNull
            ?.lineSequence()
            ?.mapNotNull { apiPortLine.find(it)?.groupValues?.get(1) }
            ?.lastOrNull()
    } ?: "9999"
val apiBaseUrlOverride = providers.gradleProperty("apiBaseUrl").orNull

android {
    namespace = "<applicationId>"
    compileSdk {
        version = release(<SDK_MAJOR>) { minorApiLevel = <SDK_MINOR> }
    }

    defaultConfig {
        applicationId = "<applicationId>"
        minSdk = 24
        targetSdk = <SDK_MAJOR>
        versionCode = 1
        versionName = "0.1.0"
    }

    buildTypes {
        debug {
            // The emulator reaches the host machine at 10.0.2.2, not localhost.
            val url = apiBaseUrlOverride ?: "http://10.0.2.2:$apiPort/"
            buildConfigField("String", "API_BASE_URL", "\"$url\"")
        }
        release {
            // Placeholder host until production exists: pass -PapiBaseUrl=https://... to release.
            val url = apiBaseUrlOverride ?: "https://api.example.invalid/"
            buildConfigField("String", "API_BASE_URL", "\"$url\"")
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_<JDK_MAJOR>
        targetCompatibility = JavaVersion.VERSION_<JDK_MAJOR>
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    lint {
        // Version advice contradicts the pinned catalog (dependencies.md), and these
        // checks query the network, so their answer changes from day to day.
        disable += setOf("AndroidGradlePluginVersion", "GradleDependency", "NewerVersionAvailable")
    }
}

room3 {
    schemaDirectory("$projectDir/schemas")
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.navigation3)
    implementation(libs.androidx.navigation3.runtime)
    implementation(libs.androidx.navigation3.ui)
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.ui.tooling.preview)
    debugImplementation(libs.androidx.compose.ui.tooling)
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.androidx.hilt.lifecycle.viewmodel.compose)
    implementation(libs.kotlinx.serialization.json)
    implementation(libs.retrofit)
    implementation(libs.retrofit.kotlinx.serialization)
    implementation(libs.androidx.room3.runtime)
    ksp(libs.androidx.room3.compiler)
    implementation(libs.androidx.datastore.preferences)

    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.turbine)
}
```

Notes that matter:
- No `kotlinOptions` block and no `kotlin-android` plugin (dependencies.md).
- `release(37) { minorApiLevel = 2 }` is AGP 9.4's DSL for platform 37.2 (`CompileSdkSpec` and
  `CompileSdkReleaseSpec` in `gradle-common-api`); a plain `compileSdk = 37` builds against 37.0.
- `proguard-android-optimize.txt` is the only default file AGP 9 accepts; `proguard-android.txt`
  is rejected.
- `room3 { schemaDirectory(...) }` makes every build export the database schema to
  `app/schemas/<applicationId>.data.AppDatabase/<version>.json`. Commit that directory: the
  first migration is generated and tested against the previous version's JSON, and a schema that
  was never committed cannot be recovered from a shipped app.
- AGP 9 creates unit-test tasks only for the tested build type, so the test task is
  `testDebugUnitTest` and there is no `testReleaseUnitTest`. That is expected, not a gap.

### `app/proguard-rules.pro`

```
# App-specific R8 rules. Retrofit, kotlinx.serialization and Hilt ship their own.
```

### `app/src/main/AndroidManifest.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:name=".App"
        android:label="@string/app_name"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

### `app/src/main/res/values/strings.xml`

```xml
<resources>
    <string name="app_name"><App Name></string>
    <string name="status_title">Server status</string>
    <string name="status_online">Online</string>
    <string name="status_offline">Offline</string>
    <string name="status_retry">Retry</string>
    <string name="status_recent_title">Recent checks</string>
    <string name="status_check_entry">%1$s %2$s</string>
</resources>
```

The debug-only manifest and network security config are in config-env.md.

## Phase 4: seed slice (server status)

One vertical slice that proves DI, networking, state and UI are wired: the app calls the
backend's `GET /ping`, shows Online or Offline, and records each result in Room so the last
five checks survive a restart. Both house backends serve `/ping` outside
the `/api` prefix (NestJS answers text `pong`, FastAPI a JSON string), so the client reads
the status code and ignores the body. That is also why `API_BASE_URL` is the server root,
not `.../api/`: later endpoints are declared as `api/v1/...` relative paths. When the repo has
a backend, confirm it rather than trusting this paragraph: NestJS lists `/ping` in the
`exclude` of `setGlobalPrefix` in `main.ts`; FastAPI mounts the ping route on the app, not on
the `/api` router. If it cannot be confirmed (a partial backend with no `main.ts`, say), it
counts as unconfirmed, and the report's Unverified line says so: no gate here would catch a
404, the app would just show Offline.

It deliberately has no auth. The web scaffold seeds a login screen against routes the backend
does not ship; a mobile copy of that gap would be a second screen that cannot work.

### `App.kt`

```kotlin
package <applicationId>

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

@HiltAndroidApp
class App : Application()
```

### `MainActivity.kt`

```kotlin
package <applicationId>

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.material3.MaterialTheme
import androidx.lifecycle.viewmodel.navigation3.rememberViewModelStoreNavEntryDecorator
import androidx.navigation3.runtime.NavKey
import androidx.navigation3.runtime.entryProvider
import androidx.navigation3.runtime.rememberNavBackStack
import androidx.navigation3.runtime.rememberSaveableStateHolderNavEntryDecorator
import androidx.navigation3.ui.NavDisplay
import <applicationId>.status.StatusScreen
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.serialization.Serializable

@Serializable
data object Status : NavKey

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MaterialTheme {
                val backStack = rememberNavBackStack(Status)
                NavDisplay(
                    backStack = backStack,
                    onBack = { backStack.removeLastOrNull() },
                    entryDecorators =
                        listOf(
                            rememberSaveableStateHolderNavEntryDecorator(),
                            rememberViewModelStoreNavEntryDecorator()
                        ),
                    entryProvider =
                        entryProvider {
                            entry<Status> { StatusScreen() }
                        }
                )
            }
        }
    }
}
```

Navigation 3 keys are `@Serializable` so the back stack survives process death; that is why
the serialization plugin is applied. The ViewModel store decorator scopes each screen's
ViewModel to its back stack entry.

### `status/StatusApi.kt`

```kotlin
package <applicationId>.status

import retrofit2.Response
import retrofit2.http.GET

interface StatusApi {
    // Liveness probe, served outside the /api prefix. The body differs per backend, so it is ignored.
    @GET("ping")
    suspend fun ping(): Response<Unit>
}
```

### `status/StatusCheck.kt`

```kotlin
package <applicationId>.status

import androidx.room3.Entity
import androidx.room3.PrimaryKey

@Entity(tableName = "status_checks")
data class StatusCheck(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    // Epoch millis.
    val checkedAt: Long,
    val online: Boolean
)
```

### `status/StatusCheckDao.kt`

```kotlin
package <applicationId>.status

import androidx.room3.Dao
import androidx.room3.Insert
import androidx.room3.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface StatusCheckDao {
    @Insert
    suspend fun insert(check: StatusCheck)

    @Query("SELECT * FROM status_checks ORDER BY checkedAt DESC LIMIT 5")
    fun recent(): Flow<List<StatusCheck>>
}
```

Room's KSP processor validates this SQL against the entity and generates the implementation;
a typo in a column name fails `kspDebugKotlin`, not the app at runtime. The `Flow` re-emits
whenever the table changes, so the screen updates without a manual reload. Room 3 accepts only
`suspend` DAO functions or ones returning a reactive type such as `Flow`.

### `status/StatusRepository.kt`

```kotlin
package <applicationId>.status

import java.io.IOException
import kotlinx.coroutines.flow.Flow

interface StatusRepository {
    val recentChecks: Flow<List<StatusCheck>>

    suspend fun check(): Boolean
}

class NetworkStatusRepository(private val api: StatusApi, private val dao: StatusCheckDao) :
    StatusRepository {
    override val recentChecks: Flow<List<StatusCheck>> = dao.recent()

    override suspend fun check(): Boolean {
        val online = try {
            api.ping().isSuccessful
        } catch (e: IOException) {
            false
        }
        dao.insert(StatusCheck(checkedAt = System.currentTimeMillis(), online = online))
        return online
    }
}
```

Only `IOException` (no route, refused, timeout) means Offline. Anything else is a bug and
should crash loudly in a debug build rather than display as a network state.

### `status/StatusModule.kt`

```kotlin
package <applicationId>.status

import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import retrofit2.Retrofit

@Module
@InstallIn(SingletonComponent::class)
object StatusModule {
    @Provides
    fun statusApi(retrofit: Retrofit): StatusApi = retrofit.create(StatusApi::class.java)

    @Provides
    fun statusRepository(api: StatusApi, dao: StatusCheckDao): StatusRepository =
        NetworkStatusRepository(api, dao)
}
```

### `di/NetworkModule.kt`

```kotlin
package <applicationId>.di

import <applicationId>.BuildConfig
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {
    private val json = Json { ignoreUnknownKeys = true }

    @Provides
    @Singleton
    fun retrofit(): Retrofit = Retrofit
        .Builder()
        .baseUrl(BuildConfig.API_BASE_URL)
        .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
        .build()
}
```

One `Retrofit` for the app; each feature module asks for it and creates its own API
interface, as `StatusModule` does.

### `data/AppDatabase.kt`

```kotlin
package <applicationId>.data

import androidx.room3.Database
import androidx.room3.RoomDatabase
import <applicationId>.status.StatusCheck
import <applicationId>.status.StatusCheckDao

@Database(entities = [StatusCheck::class], version = 1)
abstract class AppDatabase : RoomDatabase() {
    abstract fun statusCheckDao(): StatusCheckDao
}
```

One database for the app. A new feature adds its entity to `entities`, its DAO getter here,
bumps `version` and adds a migration.

### `di/StorageModule.kt`

```kotlin
package <applicationId>.di

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.preferencesDataStoreFile
import androidx.room3.Room
import <applicationId>.data.AppDatabase
import <applicationId>.status.StatusCheckDao
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object StorageModule {
    @Provides
    @Singleton
    fun appDatabase(@ApplicationContext context: Context): AppDatabase =
        Room.databaseBuilder(context, AppDatabase::class.java, "app.db").build()

    @Provides
    fun statusCheckDao(database: AppDatabase): StatusCheckDao = database.statusCheckDao()

    @Provides
    @Singleton
    fun settingsDataStore(@ApplicationContext context: Context): DataStore<Preferences> =
        PreferenceDataStoreFactory.create { context.preferencesDataStoreFile("settings") }
}
```

No `setDriver(...)`: on Android, Room 3's builder falls back to the platform
`AndroidSQLiteDriver` (dependencies.md).

The DataStore is `@Singleton` on purpose: two DataStore instances on the same file throw at
runtime. Nothing in the seed reads it yet; it is ready for the first settings feature, which
injects `DataStore<Preferences>` instead of creating its own.

### `status/StatusViewModel.kt`

```kotlin
package <applicationId>.status

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

sealed interface StatusUiState {
    data object Loading : StatusUiState

    data object Online : StatusUiState

    data object Offline : StatusUiState
}

@HiltViewModel
class StatusViewModel
@Inject
constructor(private val repository: StatusRepository) :
    ViewModel() {
    private val _state = MutableStateFlow<StatusUiState>(StatusUiState.Loading)
    val state: StateFlow<StatusUiState> = _state.asStateFlow()

    val recentChecks: StateFlow<List<StatusCheck>> =
        repository.recentChecks.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5_000),
            emptyList()
        )

    init {
        refresh()
    }

    fun refresh() {
        _state.value = StatusUiState.Loading
        viewModelScope.launch {
            _state.value =
                if (repository.check()) StatusUiState.Online else StatusUiState.Offline
        }
    }
}
```

### `status/StatusScreen.kt`

```kotlin
package <applicationId>.status

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import <applicationId>.BuildConfig
import <applicationId>.R
import java.text.DateFormat
import java.util.Date

@Composable
fun StatusScreen(viewModel: StatusViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val recentChecks by viewModel.recentChecks.collectAsStateWithLifecycle()
    StatusContent(state = state, recentChecks = recentChecks, onRetry = viewModel::refresh)
}

@Composable
fun StatusContent(
    state: StatusUiState,
    recentChecks: List<StatusCheck>,
    onRetry: () -> Unit,
    modifier: Modifier = Modifier
) {
    Scaffold(modifier = modifier) { padding ->
        Column(
            modifier =
                Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .padding(24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text(
                stringResource(R.string.status_title),
                style = MaterialTheme.typography.headlineSmall
            )
            Text(BuildConfig.API_BASE_URL, style = MaterialTheme.typography.bodySmall)
            when (state) {
                StatusUiState.Loading -> CircularProgressIndicator()
                StatusUiState.Online -> Text(stringResource(R.string.status_online))
                StatusUiState.Offline -> Text(stringResource(R.string.status_offline))
            }
            Button(onClick = onRetry, enabled = state != StatusUiState.Loading) {
                Text(stringResource(R.string.status_retry))
            }
            Text(
                stringResource(R.string.status_recent_title),
                style = MaterialTheme.typography.titleSmall
            )
            recentChecks.forEach { check ->
                val time = DateFormat.getTimeInstance().format(Date(check.checkedAt))
                val result =
                    stringResource(
                        if (check.online) R.string.status_online else R.string.status_offline
                    )
                Text(
                    stringResource(R.string.status_check_entry, time, result),
                    style = MaterialTheme.typography.bodySmall
                )
            }
        }
    }
}

@Preview
@Composable
private fun StatusContentPreview() {
    MaterialTheme {
        StatusContent(
            state = StatusUiState.Online,
            recentChecks = listOf(StatusCheck(checkedAt = 0, online = true)),
            onRetry = {}
        )
    }
}
```

The stateful `StatusScreen` only adapts the ViewModel; `StatusContent` is stateless so it can be
previewed and, later, screenshot-tested without Hilt or a database: the preview passes its own
list.

### `app/src/test/kotlin/<pkg-path>/status/StatusViewModelTest.kt`

```kotlin
package <applicationId>.status

import app.cash.turbine.test
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class StatusViewModelTest {
    @Before
    fun setUp() = Dispatchers.setMain(StandardTestDispatcher())

    @After
    fun tearDown() = Dispatchers.resetMain()

    @Test
    fun reportsOnlineWhenPingSucceeds() = runTest {
        val vm = StatusViewModel(FakeStatusRepository(online = true))
        vm.state.test {
            assertEquals(StatusUiState.Loading, awaitItem())
            assertEquals(StatusUiState.Online, awaitItem())
        }
    }

    @Test
    fun retryAfterOfflineReportsOnline() = runTest {
        val repository = FakeStatusRepository(online = false)
        val vm = StatusViewModel(repository)
        vm.state.test {
            assertEquals(StatusUiState.Loading, awaitItem())
            assertEquals(StatusUiState.Offline, awaitItem())
            repository.online = true
            vm.refresh()
            assertEquals(StatusUiState.Loading, awaitItem())
            assertEquals(StatusUiState.Online, awaitItem())
        }
    }

    @Test
    fun eachRefreshShowsUpInRecentChecks() = runTest {
        val repository = FakeStatusRepository(online = false)
        val vm = StatusViewModel(repository)
        vm.recentChecks.test {
            assertEquals(emptyList<Boolean>(), awaitItem().map { it.online })
            assertEquals(listOf(false), awaitItem().map { it.online })
            repository.online = true
            vm.refresh()
            assertEquals(listOf(true, false), awaitItem().map { it.online })
        }
    }
}

// Stands in for the Room-backed repository: newest check first, like the DAO query.
private class FakeStatusRepository(var online: Boolean) : StatusRepository {
    private val checks = MutableStateFlow<List<StatusCheck>>(emptyList())
    override val recentChecks: Flow<List<StatusCheck>> = checks

    override suspend fun check(): Boolean {
        val entry = StatusCheck(checkedAt = checks.value.size.toLong(), online = online)
        checks.value = listOf(entry) + checks.value
        return online
    }
}
```

`viewModelScope` dispatches on `Dispatchers.Main`, which does not exist in a JVM unit test;
`setMain` supplies it, and `runTest` picks up the same scheduler so Turbine sees each state in
order. A hand-written fake, not a mocking library (dependencies.md). The fake keeps checks in
memory, so no test opens the Room database: that would need an emulator or Robolectric. Room's
correctness is proven at compile time instead (`StatusCheckDao.kt` notes).

Gate for phases 3 and 4: `./gradlew assembleDebug testDebugUnitTest` exits 0 with 3 tests
passing (`app/build/test-results/testDebugUnitTest/*.xml`), and
`app/schemas/<applicationId>.data.AppDatabase/1.json` exists.

## Skeleton variant (only when the user asked for a bare skeleton)

Write `App.kt` as above and this `MainActivity.kt` instead of the Navigation 3 one; skip
`status/`, `di/`, `data/` and the test. Trim `strings.xml` to the `app_name` line. The manifest from
phase 3 is unchanged and still resolves `.App` and `.MainActivity`.

```kotlin
package <applicationId>

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.material3.MaterialTheme
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { MaterialTheme { } }
    }
}
```

The dependencies stay as declared, so the first real screen needs no build change. Gate:
`./gradlew assembleDebug` exits 0; `testDebugUnitTest` has no sources to run, and with no
`@Database` there is no `app/schemas/` to check.

## Idempotency

A file that already exists is the user's code from here on. Leave it, even if it differs from
this page; report the difference instead. Only create the files that are missing. If
`MainActivity.kt` exists but has no `Status` entry, do not edit it in: say so in the report.
The same holds for `StatusCheck.kt`, `StatusCheckDao.kt`, `data/AppDatabase.kt` and
`di/StorageModule.kt`.

`app/schemas/**` is build output that belongs in git, which is why `.gitignore` does not list
it. A build with an unchanged `@Database` rewrites the JSON byte for byte, so a re-run leaves
`git status` clean; a diff there means an entity changed without a `version` bump.
