# Phase 6: App bootstrap

`main.rs` runs the boot in five numbered steps, `lib.rs` builds the router so tests can
drive the same app, `router_groups.rs` is the one registration site. `lib.rs` names
modules written in phases 7 to 9 (`error`, `telemetry`, `health`, `openapi`, `common`),
so the crate first compiles at the end of phase 9. That is expected; do not stub them.

## src/main.rs

```rust
use std::net::SocketAddr;
use std::sync::Arc;

use api::config::Settings;
use api::state::AppState;
use api::{build_app, db, telemetry};

#[tokio::main]
async fn main() {
    // 1. config: print every problem and stop before anything else starts
    let settings = Settings::from_env().unwrap_or_else(|err| {
        eprint!("{err}");
        std::process::exit(1);
    });

    // 2. logging
    telemetry::init(settings.stage);

    // 3. database pool (no schema changes here: run the `migration` binary for that)
    let db = db::connect(&settings.db).await.unwrap_or_else(|err| {
        tracing::error!(error = %err, "cannot connect to the database");
        std::process::exit(1);
    });

    // 4. app
    let addr = SocketAddr::from(([0, 0, 0, 0], settings.api_port));
    let stage = settings.stage;
    let app = build_app(AppState {
        db,
        settings: Arc::new(settings),
    });

    // 5. serve until SIGTERM / ctrl-c, letting in-flight requests finish
    let listener = tokio::net::TcpListener::bind(addr)
        .await
        .unwrap_or_else(|err| {
            tracing::error!(error = %err, %addr, "cannot bind");
            std::process::exit(1);
        });
    tracing::info!(%addr, ?stage, "listening");
    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await
        .expect("server error");
    tracing::info!("shut down");
}

async fn shutdown_signal() {
    let ctrl_c = async {
        tokio::signal::ctrl_c()
            .await
            .expect("cannot listen for ctrl-c");
    };
    // SIGTERM is what `docker stop` and Kubernetes send; Windows has no SIGTERM, only ctrl-c
    #[cfg(unix)]
    let terminate = async {
        tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
            .expect("cannot listen for SIGTERM")
            .recv()
            .await;
    };
    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();
    tokio::select! {
        _ = ctrl_c => {},
        _ = terminate => {},
    }
}
```

Config is read before logging exists, so a config error goes to stderr with `eprint!`
(the `Display` of `ConfigError` already ends in a newline). Shutdown listens for ctrl-c on
every platform and for SIGTERM on Unix only, because `tokio::signal::unix` does not exist
on Windows; there the `terminate` branch is a future that never completes. In the golden
image a SIGTERM stopped the container in 0.2 s and logged `shut down`; with this version
(2026-11-30) the same held for `docker compose stop app` (0.2 s, `shut down`, exit 0), and a
host `target/debug/api` logged `shut down` and exited 0 on both SIGTERM and SIGINT.

Windows, what was and was not proven (2026-11-30, cross-checked from macOS): the old
unix-only `shutdown_signal` failed `cargo check --target x86_64-pc-windows-msvc` with
``error[E0433]: cannot find `unix` in `signal` ``. With the version above,
`cargo check --workspace --all-targets` and
`cargo clippy --workspace --all-targets -- -D warnings` pass for `x86_64-pc-windows-gnu` and
`x86_64-pc-windows-msvc` on rustc 1.100.1, and the gnu `cargo check` passes on 1.94.1, on a
copy whose only change is sea-orm's `runtime-tokio-rustls` swapped for `runtime-tokio`.
The swap was needed because the real manifests stop in `ring`'s C build script on a macOS
host (no `x86_64-w64-mingw32-gcc`, no Windows `assert.h`); it touches no file under
`src/`, `tests/` or `migration/src/`. Not proven: `ring` building with a real Windows C toolchain,
linking, and running the binary or the tests on Windows.

## src/lib.rs

```rust
pub mod common;
pub mod config;
pub mod db;
pub mod domains;
pub mod error;
pub mod health;
pub mod openapi;
pub mod router_groups;
pub mod stage;
pub mod state;
pub mod telemetry;

use std::any::Any;
use std::time::Duration;

use axum::Router;
use axum::extract::Request;
use axum::http::{HeaderName, HeaderValue};
use axum::middleware::{self, Next};
use axum::response::{IntoResponse, Response};
use tower_http::catch_panic::CatchPanicLayer;
use tower_http::cors::{AllowHeaders, AllowMethods, CorsLayer};

use crate::error::AppError;
use crate::state::AppState;

/// A request that is not answered within this time is cancelled and gets `REQUEST_TIMEOUT`.
const REQUEST_TIMEOUT: Duration = Duration::from_secs(30);

/// The whole HTTP app. `main` serves it; the tests in `tests/` drive it with `oneshot`.
pub fn build_app(state: AppState) -> Router {
    let (client_router, client_doc) = openapi::mount(router_groups::client_routes(), "API Client");
    let (admin_router, admin_doc) = openapi::mount(router_groups::admin_routes(), "API Admin");

    let mut router = Router::new()
        .merge(health::routes())
        .merge(client_router)
        .merge(admin_router);
    if state.settings.stage.is_local_like() {
        router = router.merge(openapi::swagger_ui(client_doc, admin_doc));
    }

    let cors = cors(&state.settings.cors_origins);
    let router = router
        .fallback(route_not_found)
        .method_not_allowed_fallback(method_not_allowed)
        .with_state(state)
        // Innermost first: the timeout cancels a slow handler, then a panic becomes a 500.
        // Both sit inside the trace layer, so their responses are logged with the request id.
        .layer(middleware::from_fn(request_timeout))
        .layer(CatchPanicLayer::custom(panic_response));
    // CORS is the outermost layer: it answers a preflight before any handler runs, and its headers
    // land on every response, 404s and errors included.
    telemetry::with_request_tracing(router).layer(cors)
}

/// The browser apps on `CORS_ORIGINS` (the Next.js web app) may call the api with cookies.
/// With credentials `*` is not allowed, so methods and headers mirror what the preflight asks for.
fn cors(origins: &[HeaderValue]) -> CorsLayer {
    CorsLayer::new()
        .allow_origin(origins.to_vec())
        .allow_credentials(true)
        .allow_methods(AllowMethods::mirror_request())
        .allow_headers(AllowHeaders::mirror_request())
        // error bodies carry no path: the web app reads this header to report which request failed
        .expose_headers([HeaderName::from_static("x-request-id")])
}

async fn route_not_found() -> AppError {
    AppError::not_found("ROUTE_NOT_FOUND", "존재하지 않는 경로입니다")
}

/// A known path called with a method it has no handler for.
async fn method_not_allowed() -> AppError {
    AppError::MethodNotAllowed
}

/// Dropping the handler's future cancels it: an open transaction rolls back.
async fn request_timeout(request: Request, next: Next) -> Response {
    match tokio::time::timeout(REQUEST_TIMEOUT, next.run(request)).await {
        Ok(response) => response,
        Err(_) => {
            tracing::warn!(timeout = ?REQUEST_TIMEOUT, "request timed out");
            AppError::Timeout.into_response()
        }
    }
}

/// Without this a panic in a handler closes the connection with no response.
fn panic_response(panic: Box<dyn Any + Send + 'static>) -> Response {
    let detail = if let Some(text) = panic.downcast_ref::<String>() {
        text.as_str()
    } else if let Some(text) = panic.downcast_ref::<&str>() {
        text
    } else {
        "unknown panic payload"
    };
    AppError::internal(format!("handler panicked: {detail}")).into_response()
}
```

The app is a library with a thin `main`, so `tests/` call `build_app` with a test
`AppState` and hit the real router in-process (testing.md). Every module is `pub`: the
tests and `src/bin/export-openapi.rs` (monorepo) are separate crates.

CORS follows `fastapi-bootstrap`: an explicit allow-list from `CORS_ORIGINS`
(config-env.md), credentials allowed so the Next.js app can send cookies, any method and
header. `tower-http` panics at startup on `allow_credentials(true)` combined with `Any`
methods or headers, so the layer mirrors the preflight's `Access-Control-Request-Method` and
`-Headers` instead, which is what `*` means without credentials. The layer goes on last, so
it is the outermost: an `OPTIONS` preflight is answered by `CorsLayer` itself, and the
`ROUTE_NOT_FOUND` 404, the 405 (both measured) and every other `AppError` response
carry `access-control-allow-origin` for an allowed origin. A disallowed origin gets
no `access-control-allow-origin`, and the browser blocks the call. The cost of the
outermost spot: a preflight never reaches the trace layer, so it is not logged and has no
`x-request-id`. Every other response exposes `x-request-id` to the browser
(`expose_headers`): `ErrorBody` has no `path`, so that header is how the web app names a
failed request, and without the expose a cross-origin script cannot read it.

The unknown-route fallback returns the standard error body with `ROUTE_NOT_FOUND`, and
`method_not_allowed_fallback` does the same for a known path called with the wrong method:
405 `METHOD_NOT_ALLOWED`. axum's `allow` header stays (`allow: GET,HEAD` on `POST /ping`),
and the routes nested under `/api/v1` are covered too (both measured on axum 0.8.9).

Two layers sit between the router and the trace layer. `request_timeout` cancels a request
that has not answered within `REQUEST_TIMEOUT` (30 s) and answers 408 `REQUEST_TIMEOUT`;
dropping the handler's future drops an open transaction, which rolls it back. It bounds the
time until the response starts, not a streamed body. `CatchPanicLayer` turns a panic in a
handler into the 500 `INTERNAL_ERROR` body; without it the connection closes with no
response (measured on axum 0.8.9). Both are inside the trace layer, so their responses
carry `x-request-id` and their log lines carry the request span.

Measured 2026-12-05 in the prod stage, with a panicking route, a 5 s route and the timeout
lowered to 1 s: 500 and 408 with the error body and `x-request-id`, an ERROR line
`unhandled error` with `error="handler panicked: boom"` and a WARN line `request timed out`,
both JSON with `request_id`. Rust's own panic message still goes to stderr as plain text.

## src/state.rs

```rust
use std::sync::Arc;

use sea_orm::DatabaseConnection;

use crate::config::Settings;

/// Shared by every handler. Both fields are cheap to clone (the pool and the settings are behind an Arc).
#[derive(Clone)]
pub struct AppState {
    pub db: DatabaseConnection,
    pub settings: Arc<Settings>,
}
```

Handlers take `State(state): State<AppState>` and build their service from `&state.db`.
No DI container, no extension maps.

## src/router_groups.rs (empty until phase 12)

```rust
//! The single place a domain's routes are registered. `build_app` mounts these two lists
//! under `/api/v1`, and `openapi.rs` builds the client, admin and all documents from the very
//! same lists, so a registered route can never be missing from its document (or leak into the other).

use utoipa_axum::router::OpenApiRouter;

use crate::state::AppState;

/// Endpoints the client app calls: `/api/v1/<domain>`.
pub fn client_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new()
}

/// Endpoints the admin console calls: `/api/v1/admin/<domain>`.
/// Public until the project has auth: then put its extractor on this whole group in `build_app`
/// (`admin_router.route_layer(from_extractor_with_state::<..>(..))`), not on each handler.
pub fn admin_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new()
}
```

What a registered domain looks like (`axum-domain-module` writes this, shown so the shape
is clear; golden `user` domain):

```rust
use crate::domains::user;
// ...
pub fn client_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new().merge(user::client::routes())
}

pub fn admin_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new().merge(user::admin::routes())
}
```

The registration sites for a domain are exactly three: `src/domains/mod.rs`, this file,
and `migration/src/lib.rs`. One merge per route set feeds the router and all three
OpenAPI documents. **G14:** merging the same handler twice panics at boot with
``Overlapping method route. Handler for `GET /user/{id}` already exists``; an admin route
merged into the client group does not panic, and only the
`each_openapi_document_lists_only_its_own_paths` test catches it (testing.md). Keep that
test.

## src/domains/mod.rs (empty until phase 12)

```rust
// One `pub mod <domain>;` line per domain, kept in alphabetical order.
```

## Gate

The five files exist; `router_groups.rs` is the only file that lists domain routes, and
`lib.rs` (plus `openapi.rs` in phase 8) reaches them only through
`router_groups::client_routes()` / `admin_routes()`. No compile yet: `lib.rs` forward-references phases 7 to 9. The
first `cargo build` gate is at the end of phase 9.
