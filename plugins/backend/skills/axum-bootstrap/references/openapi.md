# Phase 8: OpenAPI multi-doc

Three documents, client / admin / all, built by utoipa from the same `router_groups`
lists `build_app` mounts. A route is registered once and appears in exactly one of the
client and admin documents, and in `all`.

## src/openapi.rs

```rust
use axum::Router;
use utoipa::openapi::{InfoBuilder, OpenApi, OpenApiBuilder};
use utoipa_axum::router::OpenApiRouter;
use utoipa_swagger_ui::{Config, SwaggerUi, Url};

use crate::router_groups;
use crate::state::AppState;

/// Mounts one route group under `/api/v1` and returns its router together with its own document.
/// The document is collected from the same `#[utoipa::path]` handlers the router serves.
pub fn mount(routes: OpenApiRouter<AppState>, title: &str) -> (Router<AppState>, OpenApi) {
    OpenApiRouter::with_openapi(document(title))
        .nest("/api/v1", routes)
        .split_for_parts()
}

/// Client + admin in one document.
pub fn all(client: &OpenApi, admin: &OpenApi) -> OpenApi {
    let mut all = client.clone();
    all.merge(admin.clone());
    all.info.title = "API All".to_string();
    all
}

/// The full document without starting a server (the `export-openapi` binary uses this).
pub fn all_document() -> OpenApi {
    let (_, client) = mount(router_groups::client_routes(), "API Client");
    let (_, admin) = mount(router_groups::admin_routes(), "API Admin");
    all(&client, &admin)
}

/// Swagger UI at `/docs` with a selector for the three documents, each also served as JSON
/// under `/openapi/`. `build_app` mounts this only when `stage.is_local_like()`.
pub fn swagger_ui(client: OpenApi, admin: OpenApi) -> SwaggerUi {
    let all = all(&client, &admin);
    SwaggerUi::new("/docs")
        .url(Url::with_primary("all", "/openapi/all.json", true), all)
        .url(Url::new("client", "/openapi/client.json"), client)
        .url(Url::new("admin", "/openapi/admin.json"), admin)
        // keeps a pasted Bearer token across page reloads
        .config(Config::default().persist_authorization(true))
}

fn document(title: &str) -> OpenApi {
    OpenApiBuilder::new()
        .info(InfoBuilder::new().title(title).version("1.0.0"))
        .build()
}
```

`all_document` is in both layouts (it costs nothing); only the monorepo has a binary
that calls it.

## URLs

| URL | What | When |
|---|---|---|
| `/docs/` | Swagger UI, `all` selected, a dropdown for `client` / `admin` | local-like stages only |
| `/openapi/all.json`, `/openapi/client.json`, `/openapi/admin.json` | the three documents | local-like stages only |
| `/ping`, `/api/health` | not in any document | always |

`build_app` merges `swagger_ui(...)` only when `stage.is_local_like()` (local, docker,
test). With `STAGE=prod` (also `dev`, `staging`) `/docs/` and `/openapi/all.json` return 404
through the `ROUTE_NOT_FOUND` fallback, while `/ping` stays 200 (measured).

## Gotchas

- **G8: `GET /docs` answers 303 to `/docs/`.** Every check uses `/docs/`, or `curl -L`.
  A gate that expects 200 from `/docs` fails on a healthy app.
- **G7: `///` on a `ToSchema` type or field becomes its OpenAPI description.** Write
  `///` in Korean, for the API reader. Notes for developers go in `//`. That is why the
  struct comment on `ErrorBody` and `Paginated<T>` is `//` while their fields carry Korean
  `///`.
- **G9: a generic response gets an inlined component name.** `Paginated<ClientUserRes>`
  is published as `Paginated_ClientUserRes`. Accepted in the golden project: naming each
  list wrapper by hand would mean one wrapper struct per domain.

## Authoring rules (enforced by axum-domain-module)

- Route paths in a domain are relative: `/user`, `/admin/user`. `mount` adds `/api/v1`.
- Every `#[utoipa::path]` sets `operation_id = "<interface>_<verb>_<domain>"`
  (`admin_list_user`). utoipa defaults the id to the function name, admin and client both
  name theirs `list`, and openapi-typescript turns the duplicate into `TS2300: Duplicate
  identifier 'list'` in `api.d.ts` (measured 2026-12-11; hidden by `skipLibCheck`, so a Next
  typecheck stays green). `tests/http.rs` checks uniqueness (testing.md).
- Every `#[utoipa::path]` has a Korean `tag` (the domain name, same in client and admin;
  the documents are already split) and a Korean noun-form `summary` ("사용자 목록 조회").
- Every 4xx is declared as `body = ErrorBody, description = "<CODE>"`, listing the codes
  the handler can return.
- Query parameters come from an `IntoParams` struct (`params(PaginationQuery)`); path
  parameters are spelled out (`("id" = i64, Path, description = "사용자 ID")`), read with
  `ApiPath` and declared as `(status = 400, body = ErrorBody, description = "INVALID_PATH")`.
- Wire keys are camelCase (`#[serde(rename_all = "camelCase")]` on every DTO).

## Monorepo: `export-openapi` binary and `codegen:api`

`src/bin/export-openapi.rs`
```rust
//! Prints the full OpenAPI document (client + admin) to stdout. Needs no env and no database.
//! Root `pnpm codegen:api` turns it into packages/contracts/src/api.d.ts.

fn main() {
    let document = api::openapi::all_document();
    println!("{}", document.to_pretty_json().expect("OpenAPI to JSON"));
}
```

A second binary in the `api` package makes `cargo run -p api` ambiguous, so `Cargo.toml` gets `default-run`
under `[package]`:

```toml
[package]
name = "api"
version = "0.1.0"
edition = "2024"
rust-version = "1.100"   # keep the line phase 1 wrote
publish = false
# src/bin/export-openapi.rs is a second binary; `cargo run -p api` still means the server
default-run = "api"
```

The repo-root `package.json` script (layout.md) runs it and generates the types:

```
"codegen:api": "cargo run -q --manifest-path apps/api/Cargo.toml --bin export-openapi > packages/contracts/openapi.json.tmp && mv packages/contracts/openapi.json.tmp packages/contracts/openapi.json && pnpm dlx openapi-typescript packages/contracts/openapi.json -o packages/contracts/src/api.d.ts"
```

Run `pnpm codegen:api` after phase 12, and again whenever a route or DTO changes. Measured:
openapi-typescript 7.13.0, 7.4 s, 7 paths with the `user` and `coupon` domains. Before
any domain exists the document has `"paths": {}` and the generated file has no paths.

Standalone has no binary and no `default-run`. If the project later becomes a monorepo,
add both (layout.md, conversion).

## Gate

`openapi.rs` exists, `mount` / `all_document` read `router_groups::client_routes()` and
`admin_routes()` (no second list of routes anywhere), and `lib.rs` merges `swagger_ui`
only behind `is_local_like()`. Monorepo: `src/bin/export-openapi.rs`, `default-run = "api"`
and the root `codegen:api` script exist. Runtime proof in phase 13.
