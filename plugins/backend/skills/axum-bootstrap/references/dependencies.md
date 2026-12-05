# Phase 2: Dependencies

Add everything with `cargo add` from the api root. **`-p api` is required**: with
`default-members = [".", "migration"]` (build-config.md) a bare `cargo add` at the root
fails with ``error: `cargo add` could not determine which package to modify``
(measured 2026-11-30, cargo 1.100.1). Monorepo: run the same lines from `apps/api`, or add
`--manifest-path apps/api/Cargo.toml`.

## Version policy: newest that the stack accepts

Every `cargo add` below carries no version, so cargo takes the newest release and writes it
as the requirement (`axum = "0.8.9"`, a caret: `>=0.8.9, <0.9.0`). A version written here
goes stale without anyone noticing, and `rust-version` (phase 0, the newest stable Rust)
keeps cargo's resolver from holding a crate back for an older compiler.

1. **Add without a version.** Never `*`, never an exact `=x.y.z`. Reproducibility comes from
   the committed `Cargo.lock` and `--locked` in the Dockerfile (infra.md).
2. **One version per crate decides the step-downs.** Cargo resolves two majors of the same
   crate side by side without an error, and that is how a too-new crate shows up: the newest
   `axum` next to a `utoipa-axum` still built for the previous one. The gate below names such
   a crate. Find who needs the older one (`cargo tree -i <crate>@<old version>`) and re-add
   the crate on that major (`cargo add -p api axum@0.8`), then run the gate again.
3. **The references were measured on axum 0.8, sea-orm 2.0 and utoipa 6.** On a newer major
   of one of these, say so in the report and let the gates decide. If the code in the
   references no longer compiles against it, step that crate back to the measured major
   and report both the error and the step-down.

## api crate

```bash
cargo add -p api axum
cargo add -p api tokio -F macros,rt-multi-thread,signal,time
cargo add -p api sea-orm --no-default-features -F sqlx-postgres,runtime-tokio-rustls,macros,with-chrono
cargo add -p api utoipa -F axum_extras,chrono
cargo add -p api utoipa-axum
cargo add -p api utoipa-swagger-ui -F axum,vendored
cargo add -p api tower
cargo add -p api tower-http -F trace,request-id,cors,catch-panic
cargo add -p api tracing log
cargo add -p api tracing-subscriber -F env-filter,json
cargo add -p api validator -F derive
cargo add -p api serde -F derive
cargo add -p api serde_json thiserror dotenvy
cargo add -p api chrono --no-default-features -F clock,serde
cargo add -p api --dev migration --path migration
cargo add -p api --dev tower -F util
cargo add -p api --dev http-body-util
```

## migration crate

```bash
cargo add -p migration tokio -F macros,rt-multi-thread
cargo add -p migration dotenvy
cargo add -p migration sea-orm-migration --no-default-features -F cli,sqlx-postgres,runtime-tokio-rustls
```

`sea-orm-migration` has to land on the same version line as `sea-orm`; the gate checks it.

Keep one crate per `cargo add` line whenever `-F` is used: with several crates on one
line, a bare feature name is ambiguous.

## What it writes

The same keys and features as below. The version strings are whatever was newest on the
day; these are the ones cargo wrote on 2026-12-01. `cargo add` sorts the keys
alphabetically, so the order differs from the listing; that is expected and harmless.

`Cargo.toml` (after the phase 1 header)
```toml
[dependencies]
axum = "0.8.9"
tokio = { version = "1.54.1", features = ["macros", "rt-multi-thread", "signal", "time"] }
sea-orm = { version = "2.0.4", default-features = false, features = ["sqlx-postgres", "runtime-tokio-rustls", "macros", "with-chrono"] }
utoipa = { version = "6.0.0", features = ["axum_extras", "chrono"] }
utoipa-axum = "0.3.0"
utoipa-swagger-ui = { version = "10.0.2", features = ["axum", "vendored"] }
tower = "0.5.3"
tower-http = { version = "0.7.1", features = ["trace", "request-id", "cors", "catch-panic"] }
tracing = "0.1.44"
log = "0.4.35"
tracing-subscriber = { version = "0.3.23", features = ["env-filter", "json"] }
validator = { version = "0.21.0", features = ["derive"] }
serde = { version = "1.0.229", features = ["derive"] }
serde_json = "1.0.154"
thiserror = "2.0.21"
dotenvy = "0.15.7"
chrono = { version = "0.4.45", default-features = false, features = ["clock", "serde"] }

[dev-dependencies]
migration = { path = "migration" }
tower = { version = "0.5.3", features = ["util"] }
http-body-util = "0.1.5"
```

`migration/Cargo.toml` (after its header)
```toml
[dependencies]
tokio = { version = "1.54.1", features = ["macros", "rt-multi-thread"] }
dotenvy = "0.15.7"
sea-orm-migration = { version = "2.0.4", default-features = false, features = ["cli", "sqlx-postgres", "runtime-tokio-rustls"] }
```

Also in the lock that day: sea-query 1.0.2, sqlx 0.9.1, utoipa-gen 6.0.1.

## Why each feature

- `sea-orm` with `default-features = false`: the 2.0.4 default set adds `with-json`,
  `with-rust_decimal`, `with-uuid`, `with-time`, `stream` and a sqlite flag, none of which
  this scaffold uses. `sqlx-postgres` + `runtime-tokio-rustls` is the Postgres driver on
  tokio with rustls (no OpenSSL in the image), `macros` is `DeriveEntityModel` and
  `#[sea_orm::model]`, `with-chrono` maps `timestamptz` to `DateTimeUtc`.
- `sea-orm-migration` with `cli`: `migration/src/main.rs` calls
  `cli::run_cli_with_custom_connection` (persistence.md). The same `sqlx-postgres` +
  `runtime-tokio-rustls` pair as the api, so one sqlx build serves both crates.
- `utoipa` `axum_extras`: path parameters and `IntoParams` understand axum extractors.
  `chrono`: `DateTimeUtc` fields get a `date-time` schema. Chosen without measuring the
  build without `axum_extras` (open point).
- `utoipa-swagger-ui` `vendored`: the Swagger UI assets come from the
  `utoipa-swagger-ui-vendored` crate. Without it, the build script downloads the Swagger UI
  zip from github.com (`SWAGGER_UI_DOWNLOAD_URL`), which breaks offline and in locked-down
  Docker builds. Chosen unmeasured: nobody timed the build without it.
- `tokio` `signal`: graceful shutdown on SIGTERM / ctrl-c (bootstrap-app.md). `time`:
  `tokio::time::timeout` for the request timeout in `build_app`.
- `tower-http` `trace` + `request-id`: the request span and `x-request-id` (observability.md).
  `cors`: the `CorsLayer` in `build_app` that lets the browser app on `CORS_ORIGINS` call
  the api (bootstrap-app.md). `catch-panic`: `CatchPanicLayer`, which answers a handler
  panic with the 500 error body.
- `tracing-subscriber` `env-filter` + `json`: `RUST_LOG` filtering and the non-local JSON
  format.
- `log`: only for `log::LevelFilter` in `db.rs` (sqlx logs through `log`).
- `chrono`, if it ever has to be stepped down, takes a full version (`chrono@0.4.45`), not
  `chrono@0.4`: `cargo add` checks features against the lowest version the requirement
  allows, and chrono 0.4.0 has no `clock`, so `chrono@0.4 -F clock` fails with
  `unrecognized feature for crate chrono: clock` (cargo 1.100.1, 2026-11-30).
- `chrono` without default features: `clock` for `Utc::now()`, `serde` for DTOs. The
  defaults (`clock`, `std`, `oldtime`, `wasmbind`) add wasm bindings nobody uses.
- dev: `migration` so tests run `Migrator::up` per test schema, `tower` `util` for
  `oneshot`, `http-body-util` to read response bodies.

Not in the bundle: `async-trait` (the migration crate gets it through
`sea_orm_migration::prelude`, and repositories set `updated_at` themselves instead of a
`before_save` hook), `anyhow` (errors are typed `AppError`), `uuid` (ids are `i64`). Add a
crate when a domain needs it, not in the scaffold.

## Gate

`cargo build` warns about unused dependencies until phases 4 to 9 write the code that uses
them. That is expected here; the gate is the exit code and the two tree lines.

From the api root:

```bash
cargo build                          # both crates, thanks to default-members
# one version per crate that has satellites; prints nothing when the tree is clean
for c in axum utoipa tower tower-http tokio sea-orm sea-orm-migration; do
  cargo tree -i "$c" --depth 0 >/dev/null 2>&1 || echo "more than one version: $c"
done
cargo tree -i sea-orm --depth 0; cargo tree -i sea-orm-migration --depth 0   # the same version on both lines
```

`cargo tree -i <crate>` errors when two versions are in the graph ("There are multiple
`<crate>` packages", or "specification `<crate>` is ambiguous" on newer cargo). Two axum versions means some crate pulled an older axum and
its extractors stop implementing your `FromRequest`; two utoipa versions means
`ToSchema` from one does not satisfy the other. A name printed by the loop is the
step-down of the version policy above: re-add that crate on the major its dependant
needs, and run the loop again. Do not read `cargo tree -d` for this: it also lists crates
that are built twice with one version (`log`, `thiserror`), which is harmless.

## Fallback

A resolver error (`failed to select a version`) or `rustc <version> is not supported by the
following packages:` is a stop. Report the exact cargo output. The second one means the
host's `stable` is older than `rust-version` (phase 0): with `rust-version = "1.94"` in the
manifests, `cargo build` on 1.93.1 resolved the same lock and then printed that error,
listing `api@0.1.0 requires rustc 1.94`.
