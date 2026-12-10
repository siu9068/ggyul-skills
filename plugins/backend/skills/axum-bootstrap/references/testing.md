# Phase 11: Test setup

Tests run against a **real Postgres**, never mocks. Services use the concrete repository
struct, and the HTTP tests drive the real router from `build_app` in-process with
`tower::ServiceExt::oneshot`. Isolation comes from one Postgres schema per test.

## Layout

- `src/**`: unit tests in `#[cfg(test)] mod tests` next to the code, only for pure logic
  (the scaffold has four: two in `config.rs`, two in `common/extract.rs`).
- `tests/common/mod.rs`: helpers shared by every integration test file.
- `tests/http.rs`: app-level HTTP tests (this phase).
- `tests/<domain>.rs`: one per domain, written by `axum-domain-module` (a service test and
  an HTTP test, each with its own `test_db`).

Each file in `tests/` is its own crate, so `mod common;` at the top of each pulls the
helpers in.

## tests/common/mod.rs

```rust
// Shared by every file in tests/. Each file is its own crate and uses a different subset.
#![allow(dead_code)]

use std::sync::Arc;

use api::config::{DbSettings, Settings};
use api::stage::Stage;
use api::state::AppState;
use api::{build_app, db};
use axum::Router;
use axum::body::Body;
use axum::http::{HeaderValue, Request, StatusCode};
use http_body_util::BodyExt;
use migration::{Migrator, MigratorTrait};
use sea_orm::{ConnectionTrait, Database, DatabaseConnection, DbBackend, Statement};
use serde_json::Value;
use tower::ServiceExt;

/// A fresh, fully migrated database for one test.
///
/// Every test gets its own Postgres schema `test_<name>` inside `<DB_NAME>_test`, so tests run in
/// parallel without seeing each other's rows, and the dev database is never touched. The schema is
/// dropped and recreated at the start (a failed test leaves its rows behind for inspection).
/// `name` must be unique across tests/: use the test function's name.
pub async fn test_db(name: &str) -> DatabaseConnection {
    let settings = settings();
    let test_db = DbSettings {
        name: format!("{}_test", settings.db.name),
        ..settings.db.clone()
    };
    create_database_once(&settings.db, &test_db.name).await;

    let schema = format!("test_{name}");
    let setup = connect_single(&test_db).await;
    setup
        .execute_unprepared(&format!(
            r#"DROP SCHEMA IF EXISTS "{schema}" CASCADE; CREATE SCHEMA "{schema}""#
        ))
        .await
        .expect("cannot reset the test schema");
    setup.close().await.ok();

    let mut options = db::connect_options(&test_db);
    options.set_schema_search_path(schema).max_connections(5);
    let db = Database::connect(options)
        .await
        .expect("cannot connect to the test database");
    Migrator::up(&db, None)
        .await
        .expect("migrations failed on the test schema");
    db
}

/// The real app (`build_app`) over a test database, with `STAGE=test` and
/// `CORS_ORIGINS=http://localhost:3000` whatever the `.env` says.
pub fn test_app(db: DatabaseConnection) -> Router {
    let settings = Settings {
        stage: Stage::Test,
        cors_origins: vec![HeaderValue::from_static("http://localhost:3000")],
        ..settings()
    };
    build_app(AppState {
        db,
        settings: Arc::new(settings),
    })
}

/// Sends one request through the router and returns the status and the JSON body
/// (`Value::Null` for an empty body, a JSON string for a text body).
pub async fn send(app: &Router, request: Request<Body>) -> (StatusCode, Value) {
    let response = app.clone().oneshot(request).await.unwrap();
    let status = response.status();
    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    let body = if bytes.is_empty() {
        Value::Null
    } else {
        serde_json::from_slice(&bytes)
            .unwrap_or_else(|_| Value::String(String::from_utf8_lossy(&bytes).into_owned()))
    };
    (status, body)
}

pub fn get(uri: &str) -> Request<Body> {
    Request::get(uri).body(Body::empty()).unwrap()
}

pub fn post_json(uri: &str, body: Value) -> Request<Body> {
    Request::post(uri)
        .header("content-type", "application/json")
        .body(Body::from(body.to_string()))
        .unwrap()
}

fn settings() -> Settings {
    Settings::from_env().unwrap_or_else(|err| panic!("tests read the same .env as the app\n{err}"))
}

/// One connection, so a session-level advisory lock and its unlock run on the same session.
async fn connect_single(settings: &DbSettings) -> DatabaseConnection {
    let mut options = db::connect_options(settings);
    options.max_connections(1).min_connections(0);
    Database::connect(options)
        .await
        .expect("cannot connect to postgres (is `docker compose up -d db` running?)")
}

/// `CREATE DATABASE` has no IF NOT EXISTS, and parallel tests race on it, so take a lock first.
async fn create_database_once(server: &DbSettings, name: &str) {
    let maintenance = DbSettings {
        name: "postgres".to_string(),
        ..server.clone()
    };
    let conn = connect_single(&maintenance).await;
    conn.execute_unprepared("SELECT pg_advisory_lock(7_262_001)")
        .await
        .unwrap();
    let exists = conn
        .query_one_raw(Statement::from_sql_and_values(
            DbBackend::Postgres,
            "SELECT 1 FROM pg_database WHERE datname = $1",
            [name.into()],
        ))
        .await
        .unwrap()
        .is_some();
    if !exists {
        conn.execute_unprepared(&format!(r#"CREATE DATABASE "{name}""#))
            .await
            .unwrap();
    }
    conn.execute_unprepared("SELECT pg_advisory_unlock(7_262_001)")
        .await
        .unwrap();
    conn.close().await.ok();
}
```

### How the isolation works

- Tests read the same repo-root `.env` as the app (`Settings::from_env`), then switch the
  database name to `<DB_NAME>_test`. The dev database is never touched.
- `<DB_NAME>_test` is created once, under a session advisory lock on the `postgres`
  maintenance database, because parallel tests race on `CREATE DATABASE`. The lock and
  unlock need the same session, hence `connect_single`.
- Each test drops and recreates its own schema `test_<name>`, sets `search_path` to it on
  its pool, and runs every migration from scratch (about 0.15 s each). That also makes
  `cargo test` a migration test: an entity that disagrees with the migrated schema fails
  here, not in production.
- Per-test transactions with rollback were ruled out: `build_app` takes a
  `DatabaseConnection`, not a transaction.
- **The `name` rule:** pass the test function's name. Two tests with the same name drop
  each other's schema mid-run. Names are unique across all of `tests/`, not per file.
- `test_app` pins `cors_origins` to `http://localhost:3000`, so the CORS test does not
  depend on what the developer's `.env` lists.
- `#![allow(dead_code)]`: every test file compiles `common` as its own module and uses a
  different subset of helpers; without the allow, clippy `-D warnings` fails on whichever
  helper a file does not call (`post_json` in `http.rs`, for example).

**G13: with the database down, tests fail after 5 s** with
``cannot connect to postgres (is `docker compose up -d db` running?): Conn(SqlxError(PoolTimedOut))``.
That is intended: the message says what to do. Start the db and re-run.

Measured on the golden project with two domains: 13 tests, 0.61 s warm, 1.51 s with a
fresh test database, stable across 5 runs at `--test-threads=16` and one at
`--test-threads=1`.

## tests/http.rs

The app-level tests. Domain tests (list pagination, validation 400, 404 codes) belong to
each domain's `tests/<d>.rs`.

```rust
//! HTTP tests: the real router from `build_app`, driven in-process with `oneshot`.

mod common;

use axum::body::Body;
use axum::http::{Request, StatusCode};
use common::{get, send, test_app, test_db};
use serde_json::Value;
use tower::ServiceExt;

#[tokio::test]
async fn ping_answers_pong() {
    let app = test_app(test_db("ping_answers_pong").await);

    let (status, body) = send(&app, get("/ping")).await;

    assert_eq!(status, StatusCode::OK);
    assert_eq!(body, "pong");
}

#[tokio::test]
async fn health_reports_the_database_up() {
    let app = test_app(test_db("health_reports_the_database_up").await);

    let (status, body) = send(&app, get("/api/health")).await;

    assert_eq!(status, StatusCode::OK);
    assert_eq!(body["info"]["database"]["status"], "up");
}

#[tokio::test]
async fn cors_preflight_from_an_allowed_origin_is_answered() {
    let app = test_app(test_db("cors_preflight_from_an_allowed_origin_is_answered").await);
    let preflight = Request::options("/api/health")
        .header("origin", "http://localhost:3000")
        .header("access-control-request-method", "GET")
        .body(Body::empty())
        .unwrap();

    let response = app.oneshot(preflight).await.unwrap();

    let headers = response.headers();
    assert_eq!(response.status(), StatusCode::OK);
    assert_eq!(
        headers["access-control-allow-origin"],
        "http://localhost:3000"
    );
    assert_eq!(headers["access-control-allow-credentials"], "true");
}

#[tokio::test]
async fn wrong_method_on_a_known_path_answers_the_error_body() {
    let app = test_app(test_db("wrong_method_on_a_known_path_answers_the_error_body").await);
    let request = Request::post("/ping").body(Body::empty()).unwrap();

    let (status, body) = send(&app, request).await;

    assert_eq!(status, StatusCode::METHOD_NOT_ALLOWED);
    assert_eq!(body["code"], "METHOD_NOT_ALLOWED");
}

#[tokio::test]
async fn each_openapi_document_lists_only_its_own_paths() {
    let app = test_app(test_db("each_openapi_document_lists_only_its_own_paths").await);

    let paths =
        |doc: Value| -> Vec<String> { doc["paths"].as_object().unwrap().keys().cloned().collect() };
    let (_, client) = send(&app, get("/openapi/client.json")).await;
    let (_, admin) = send(&app, get("/openapi/admin.json")).await;
    let (_, all) = send(&app, get("/openapi/all.json")).await;

    let (client, admin, all) = (paths(client), paths(admin), paths(all));
    assert!(!client.is_empty() && !admin.is_empty());
    assert!(
        client
            .iter()
            .all(|path| !path.starts_with("/api/v1/admin/"))
    );
    assert!(admin.iter().all(|path| path.starts_with("/api/v1/admin/")));
    assert_eq!(all.len(), client.len() + admin.len());
}

/// The generated TypeScript client keys operations by `operationId`: a duplicate (two handlers both
/// named `list`) becomes a duplicate identifier in packages/contracts/src/api.d.ts.
#[test]
fn operation_ids_are_unique_across_client_and_admin() {
    let doc = serde_json::to_value(api::openapi::all_document()).unwrap();
    let mut ids: Vec<&str> = doc["paths"]
        .as_object()
        .unwrap()
        .values()
        .flat_map(|item| item.as_object().unwrap().values())
        .filter_map(|operation| operation["operationId"].as_str())
        .collect();
    let total = ids.len();
    ids.sort_unstable();
    ids.dedup();
    assert_eq!(ids.len(), total, "duplicate operationId in {ids:?}");
}
```

`operation_ids_are_unique_across_client_and_admin` needs no database (it reads
`all_document()`) and passes on the empty scaffold. With handlers that leave `operation_id`
out it fails with `duplicate operationId in ["create", "delete", "get_one", "list"]`
(measured 2026-12-11 on the `user` domain); `axum-domain-module` sets one on every handler.

**`each_openapi_document_lists_only_its_own_paths` is red until phase 12** registers a
domain with both a client and an admin route: it asserts both documents are non-empty.
That is on purpose. It is the only check that catches an admin route merged into the
client group (G14), and an empty scaffold has nothing to separate. Do not weaken the
assertion to make phase 11 green.

## Gate

With the db up (`docker compose up -d db` from the repo root, `.env` from phase 10):

```bash
cargo test --no-run                                                  # every test target compiles
cargo test -- --skip each_openapi_document_lists_only_its_own_paths   # 4 unit + ping, health, cors preflight, 405, operation ids
cargo clippy --all-targets -- -D warnings
```

Verified on the empty skeleton: the skip run passes, and the full `cargo test` fails only
`each_openapi_document_lists_only_its_own_paths`, at its first `assert!`. Without docker,
`cargo test --no-run` + clippy is the gate and the DB-backed run moves to phase 13.
