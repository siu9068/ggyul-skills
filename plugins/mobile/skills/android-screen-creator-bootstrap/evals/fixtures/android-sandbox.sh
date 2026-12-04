#!/usr/bin/env bash
#
# File-level fixture: what android-bootstrap leaves in a nest-like monorepo (apps/api stub,
# apps/mobile/android with the status seed slice), plus one extra feature, `orders/`, carrying
# planted drift. No Gradle run is needed or possible: `gradlew` is a stub that fails, which is
# deliberate (see below).
#
# Usage:  bash evals/fixtures/android-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir> (or simulate B3), and bash evals/check.sh <dest-dir>
#
# Planted, each for a reason:
#   * Color(0xFF1E88E5) in orders/InfoCard.kt AND status/InfoCard.kt: two files, so it clears the
#     harvest bar and must become a backlog row with a proposed token.
#   * Color(0xFF9E9E9E) as body text in the same two files: #9E9E9E on #FFFFFF is 2.68:1 and fails
#     AA, so it must surface as a B2 replacement question with a "leave it unset" option, never
#     as a proposed text token.
#   * RoundedCornerShape(12.dp) in both cards: raw shape in two files.
#   * padding(13.dp) in orders/InfoCard.kt: off the 4dp scale, flagged even with no spacing tokens.
#   * `InfoCard` defined in two features: the duplicate-role case. Same name on purpose, so the
#     snapshot's "same name defined in more than one file" line can see it; the status copy is
#     unused, as a stale duplicate usually is.
#   * an Icon with contentDescription = "" in orders/InfoCard.kt.
#   * values-ko/strings.xml lacks orders_empty: a half-registered string (paired convention).
#   * gradlew is a stub that exits 1: the verify chain is declared but not runnable here, so the
#     generated skill must record it as observed-failing, not as a green check.
#   * no theme folder, bare MaterialTheme {} in MainActivity: token source `absent`.

set -euo pipefail
D="${1:-}"
[ -n "$D" ] || { echo "usage: android-sandbox.sh <dest-dir>" >&2; exit 2; }
[ -e "$D" ] && { echo "refusing to overwrite existing path: $D" >&2; exit 2; }

A="$D/apps/mobile/android"
K="$A/app/src/main/kotlin/com/acme/app"
T="$A/app/src/test/kotlin/com/acme/app"
mkdir -p "$D/apps/api/src" "$D/packages/contracts" "$A/gradle/wrapper" "$A/app/src/main/res/values" \
  "$A/app/src/main/res/values-ko" "$A/app/src/main/res/drawable" "$K/status" "$K/orders" "$K/di" "$T/status" "$T/orders"

# ---- repo root: what nestjs-bootstrap leaves --------------------------------------
printf 'packages:\n  - "apps/*"\n  - "packages/*"\n' > "$D/pnpm-workspace.yaml"
echo '{"name":"acme","private":true,"packageManager":"pnpm@11.21.0"}' > "$D/package.json"
echo '{"name":"api","private":true,"dependencies":{"@nestjs/core":"^12.0.0"}}' > "$D/apps/api/package.json"
cat > "$D/apps/api/src/orders.controller.ts" <<'TS'
import { Controller, Get } from '@nestjs/common';

@Controller('api/v1/orders')
export class OrdersController {
  // Response: { items: { id: string; title: string; status: 'PAID' | 'SHIPPED'; totalWon: number }[] }
  @Get()
  list() { return { items: [] }; }
}
TS
echo "@Get('ping') ping() { return 'pong'; }" > "$D/apps/api/src/app.controller.ts"
echo '{"name":"@app/contracts","private":true}' > "$D/packages/contracts/package.json"
printf 'API_PORT=9999\n' > "$D/.env.example"
printf '.env*\n!.env.example\nnode_modules/\n' > "$D/.gitignore"

# ---- Gradle root ---------------------------------------------------------------------
cat > "$A/settings.gradle.kts" <<'KTS'
pluginManagement {
    repositories {
        google()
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
rootProject.name = "acme-android"
include(":app")
KTS
cat > "$A/build.gradle.kts" <<'KTS'
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.kotlin.serialization) apply false
    alias(libs.plugins.ksp) apply false
    alias(libs.plugins.hilt) apply false
    alias(libs.plugins.spotless)
}
KTS
cat > "$A/gradle/libs.versions.toml" <<'TOML'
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
kotlinxSerialization = "1.11.0"
coroutines = "1.11.0"
retrofit = "3.0.0"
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
junit = { module = "junit:junit", version.ref = "junit" }
turbine = { module = "app.cash.turbine:turbine", version.ref = "turbine" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
kotlin-compose = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
hilt = { id = "com.google.dagger.hilt.android", version.ref = "hilt" }
spotless = { id = "com.diffplug.spotless", version.ref = "spotless" }
TOML
printf 'org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8\norg.gradle.caching=true\n' > "$A/gradle.properties"
printf 'root = true\n\n[*.{kt,kts}]\nktlint_code_style = android_studio\nktlint_function_naming_ignore_when_annotated_with = Composable\n' > "$A/.editorconfig"
printf '.gradle/\n.kotlin/\nbuild/\nlocal.properties\n' > "$A/.gitignore"
printf 'distributionUrl=https\\://services.gradle.org/distributions/gradle-9.8.1-bin.zip\n' > "$A/gradle/wrapper/gradle-wrapper.properties"
printf '#!/bin/sh\necho "fixture gradlew stub: no Gradle distribution in this sandbox" >&2\nexit 1\n' > "$A/gradlew"
chmod +x "$A/gradlew"

# ---- app module ---------------------------------------------------------------------
cat > "$A/app/build.gradle.kts" <<'KTS'
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
    alias(libs.plugins.hilt)
}

android {
    namespace = "com.acme.app"
    compileSdk = 37
    defaultConfig {
        applicationId = "com.acme.app"
        minSdk = 24
        targetSdk = 37
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.navigation3.ui)
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.retrofit)
    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.turbine)
}
KTS
cat > "$A/app/src/main/AndroidManifest.xml" <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <application android:name=".App" android:label="@string/app_name">
        <activity android:name=".MainActivity" android:exported="true" />
    </application>
</manifest>
XML
cat > "$A/app/src/main/res/values/strings.xml" <<'XML'
<resources>
    <string name="app_name">Acme</string>
    <string name="status_title">Server status</string>
    <string name="status_online">Online</string>
    <string name="status_offline">Offline</string>
    <string name="status_retry">Retry</string>
    <string name="orders_title">Orders</string>
    <string name="orders_empty">No orders yet</string>
    <string name="orders_error">Could not load orders</string>
</resources>
XML
cat > "$A/app/src/main/res/values-ko/strings.xml" <<'XML'
<resources>
    <string name="app_name">Acme</string>
    <string name="status_title">서버 상태</string>
    <string name="status_online">온라인</string>
    <string name="status_offline">오프라인</string>
    <string name="status_retry">다시 시도</string>
    <string name="orders_title">주문</string>
    <string name="orders_error">주문을 불러오지 못했어요</string>
</resources>
XML

cat > "$A/app/src/main/res/drawable/ic_receipt.xml" <<'XML'
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp"
    android:viewportWidth="24" android:viewportHeight="24">
    <path android:fillColor="#FF000000" android:pathData="M6,2h12v20l-3,-2l-3,2l-3,-2l-3,2z" />
</vector>
XML

# ---- seed slice, as android-bootstrap writes it -----------------------------------------
cat > "$K/App.kt" <<'KT'
package com.acme.app

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

@HiltAndroidApp
class App : Application()
KT
cat > "$K/MainActivity.kt" <<'KT'
package com.acme.app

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
import com.acme.app.orders.OrdersScreen
import com.acme.app.status.StatusScreen
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.serialization.Serializable

@Serializable
data object Status : NavKey

@Serializable
data object Orders : NavKey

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
                            entry<Orders> { OrdersScreen() }
                        }
                )
            }
        }
    }
}
KT
cat > "$K/di/NetworkModule.kt" <<'KT'
package com.acme.app.di

import com.acme.app.BuildConfig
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
KT
cat > "$K/status/StatusApi.kt" <<'KT'
package com.acme.app.status

import retrofit2.Response
import retrofit2.http.GET

interface StatusApi {
    @GET("ping")
    suspend fun ping(): Response<Unit>
}
KT
cat > "$K/status/StatusRepository.kt" <<'KT'
package com.acme.app.status

import java.io.IOException

interface StatusRepository {
    suspend fun isOnline(): Boolean
}

class NetworkStatusRepository(private val api: StatusApi) : StatusRepository {
    override suspend fun isOnline(): Boolean = try {
        api.ping().isSuccessful
    } catch (e: IOException) {
        false
    }
}
KT
cat > "$K/status/StatusModule.kt" <<'KT'
package com.acme.app.status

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
    fun statusRepository(api: StatusApi): StatusRepository = NetworkStatusRepository(api)
}
KT
cat > "$K/status/StatusViewModel.kt" <<'KT'
package com.acme.app.status

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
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

    init {
        refresh()
    }

    fun refresh() {
        _state.value = StatusUiState.Loading
        viewModelScope.launch {
            _state.value =
                if (repository.isOnline()) StatusUiState.Online else StatusUiState.Offline
        }
    }
}
KT
cat > "$K/status/StatusScreen.kt" <<'KT'
package com.acme.app.status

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
import com.acme.app.BuildConfig
import com.acme.app.R

@Composable
fun StatusScreen(viewModel: StatusViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    StatusContent(state = state, onRetry = viewModel::refresh)
}

@Composable
fun StatusContent(state: StatusUiState, onRetry: () -> Unit, modifier: Modifier = Modifier) {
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
        }
    }
}

@Preview
@Composable
private fun StatusContentPreview() {
    MaterialTheme { StatusContent(state = StatusUiState.Online, onRetry = {}) }
}
KT
cat > "$T/status/StatusViewModelTest.kt" <<'KT'
package com.acme.app.status

import app.cash.turbine.test
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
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
}

private class FakeStatusRepository(var online: Boolean) : StatusRepository {
    override suspend fun isOnline() = online
}
KT

# ---- planted: a stale duplicate card in the status feature ---------------------------------
cat > "$K/status/InfoCard.kt" <<'KT'
package com.acme.app.status

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

@Composable
fun InfoCard(title: String, subtitle: String, modifier: Modifier = Modifier) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(12.dp))
            .background(Color(0xFF1E88E5).copy(alpha = 0.08f))
            .padding(16.dp)
    ) {
        Text(title, style = MaterialTheme.typography.titleMedium, color = Color(0xFF1E88E5))
        Text(subtitle, style = MaterialTheme.typography.bodyMedium, color = Color(0xFF9E9E9E))
    }
}
KT

# ---- the extra feature: orders -----------------------------------------------------------------
cat > "$K/orders/OrdersApi.kt" <<'KT'
package com.acme.app.orders

import kotlinx.serialization.Serializable
import retrofit2.http.GET

@Serializable
data class OrderDto(val id: String, val title: String, val status: String, val totalWon: Long)

@Serializable
data class OrdersResponse(val items: List<OrderDto>)

interface OrdersApi {
    @GET("api/v1/orders")
    suspend fun list(): OrdersResponse
}
KT
cat > "$K/orders/OrdersRepository.kt" <<'KT'
package com.acme.app.orders

interface OrdersRepository {
    suspend fun orders(): List<OrderDto>
}

class NetworkOrdersRepository(private val api: OrdersApi) : OrdersRepository {
    override suspend fun orders(): List<OrderDto> = api.list().items
}
KT
cat > "$K/orders/OrdersModule.kt" <<'KT'
package com.acme.app.orders

import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import retrofit2.Retrofit

@Module
@InstallIn(SingletonComponent::class)
object OrdersModule {
    @Provides
    fun ordersApi(retrofit: Retrofit): OrdersApi = retrofit.create(OrdersApi::class.java)

    @Provides
    fun ordersRepository(api: OrdersApi): OrdersRepository = NetworkOrdersRepository(api)
}
KT
cat > "$K/orders/OrdersViewModel.kt" <<'KT'
package com.acme.app.orders

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import java.io.IOException
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface OrdersUiState {
    data object Loading : OrdersUiState

    data class Success(val orders: List<OrderDto>) : OrdersUiState

    data object Error : OrdersUiState
}

@HiltViewModel
class OrdersViewModel
@Inject
constructor(private val repository: OrdersRepository) :
    ViewModel() {
    private val _state = MutableStateFlow<OrdersUiState>(OrdersUiState.Loading)
    val state: StateFlow<OrdersUiState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        _state.value = OrdersUiState.Loading
        viewModelScope.launch {
            _state.value = try {
                OrdersUiState.Success(repository.orders())
            } catch (e: IOException) {
                OrdersUiState.Error
            }
        }
    }
}
KT
cat > "$K/orders/OrdersScreen.kt" <<'KT'
package com.acme.app.orders

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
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
import com.acme.app.R

@Composable
fun OrdersScreen(viewModel: OrdersViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    OrdersContent(state = state, onRetry = viewModel::load)
}

@Composable
fun OrdersContent(state: OrdersUiState, onRetry: () -> Unit, modifier: Modifier = Modifier) {
    Scaffold(modifier = modifier) { padding ->
        when (state) {
            OrdersUiState.Loading -> CircularProgressIndicator(Modifier.padding(padding))
            OrdersUiState.Error -> Button(onClick = onRetry, modifier = Modifier.padding(padding)) {
                Text(stringResource(R.string.orders_error))
            }
            is OrdersUiState.Success ->
                if (state.orders.isEmpty()) {
                    Text(stringResource(R.string.orders_empty), Modifier.padding(padding))
                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize().padding(padding),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        item { Text(stringResource(R.string.orders_title), style = MaterialTheme.typography.headlineSmall) }
                        items(state.orders, key = { it.id }) { InfoCard(title = it.title, subtitle = it.status) }
                    }
                }
        }
    }
}

@Preview
@Composable
private fun OrdersContentPreview() {
    MaterialTheme {
        OrdersContent(state = OrdersUiState.Success(listOf(OrderDto("1", "Coffee beans", "PAID", 18000))), onRetry = {})
    }
}
KT
cat > "$K/orders/InfoCard.kt" <<'KT'
package com.acme.app.orders

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import com.acme.app.R

@Composable
fun InfoCard(title: String, subtitle: String, modifier: Modifier = Modifier) {
    Row(
        modifier = modifier
            .clip(RoundedCornerShape(12.dp))
            .background(Color(0xFF1E88E5).copy(alpha = 0.08f))
            .padding(13.dp)
    ) {
        Icon(painterResource(R.drawable.ic_receipt), contentDescription = "")
        Column {
            Text(title, style = MaterialTheme.typography.titleMedium, color = Color(0xFF1E88E5))
            Text(subtitle, style = MaterialTheme.typography.bodyMedium, color = Color(0xFF9E9E9E))
        }
    }
}
KT
cat > "$T/orders/OrdersViewModelTest.kt" <<'KT'
package com.acme.app.orders

import app.cash.turbine.test
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class OrdersViewModelTest {
    @Before
    fun setUp() = Dispatchers.setMain(StandardTestDispatcher())

    @After
    fun tearDown() = Dispatchers.resetMain()

    @Test
    fun emitsOrdersAfterLoading() = runTest {
        val vm = OrdersViewModel(FakeOrdersRepository(listOf(OrderDto("1", "Beans", "PAID", 1))))
        vm.state.test {
            assertEquals(OrdersUiState.Loading, awaitItem())
            assertEquals(1, (awaitItem() as OrdersUiState.Success).orders.size)
        }
    }
}

private class FakeOrdersRepository(private val items: List<OrderDto>) : OrdersRepository {
    override suspend fun orders() = items
}
KT

( cd "$D" && git init -q && git add -A && git -c user.email=fixture@example.invalid -c user.name=fixture commit -qm "fixture: android-bootstrap output + orders feature" ) >/dev/null 2>&1 || true
echo "fixture written: $D"
