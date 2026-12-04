---
name: axum-domain-module
description: >-
  Adds a domain module to an existing axum + SeaORM 2.0 Rust API: "axum 프로젝트에 coupon 도메인
  추가해줘", "add an orders module to the axum api". Scaffolds src/domains/NAME in the house
  DDD-lite layout (SeaORM entity, concrete repository, service with domain error codes, utoipa
  DTOs, admin and client handlers), registers it in src/domains/mod.rs and src/router_groups.rs
  (router plus client/admin/all OpenAPI docs), and seeds a service test and an HTTP test. Use
  whenever a request on a Rust axum codebase names a new resource or table: "러스트 api에 notice
  도메인 만들어줘". Also for adding the missing admin or client side to an existing domain ("user
  모듈에 admin.rs 추가해줘"): a hand edit misses the router_groups registration and the OpenAPI
  split. Do NOT use for: bootstrapping a new axum project (axum-bootstrap), the migration
  (axum-migration; this skill hands off to it), NestJS or FastAPI projects (nestjs-domain-module,
  fastapi-domain-module), or end-to-end feature work (feature-builder, or the project's
  generated api-creator).
---

# axum Domain Module (Admin/Client dual-interface, DDD-lite)

Generate one vertical slice of a domain in a project bootstrapped by **axum-bootstrap**. Admin and
Client are split at the file level (`admin.rs`, `client.rs`) because their auth model and response
shape diverge. Inside the domain, each file owns one layer, so a reader always knows where to look:

| File | Owns |
|------|------|
| `entity.rs` | The SeaORM 2.0 table model. Columns only, no logic. |
| `repository.rs` | A concrete struct holding every query on the table. Soft-delete filtering lives only here (`active()`), and every update sets `updated_at`. |
| `service.rs` | Use-cases and domain rules. Maps DB errors such as `SqlErr::UniqueConstraintViolation` to `<DOMAIN>_<REASON>` codes. No SQL. |
| `dto.rs` | Request and response types with utoipa `ToSchema` (plus `Validate` on requests). The client response hides internal fields. |
| `admin.rs` / `client.rs` | Handlers with `#[utoipa::path]`, and the `routes()` that returns their `OpenApiRouter`. No business rules. |
| `mod.rs` | `pub mod` for the files above. |

No trait repositories, no mocks, no generics of our own: the service owns a concrete repository, and
tests run it against a real Postgres.

## Inputs (contract)

```jsonc
{
  "domainName": "coupon",              // snake_case Rust module name (kebab-case input is normalized)
  "interfaces": ["admin", "client"],   // subset; generate only what is asked
  "entity": {
    "softDeletable": true,             // adds deleted_at, active() filter, soft delete
    "fields": [
      { "name": "code", "type": "String", "unique": true, "nullable": false }
    ]
  },
  "exportContracts": false             // monorepo only, see Registration
}
```

Ask only for what blocks generation: the domain name and its fields. Defaults: `interfaces:
["admin","client"]`, `softDeletable: false`, `unique: false`, `nullable: false`, `exportContracts`
true only when the repo has `packages/contracts/` and a root `package.json` script `codegen:api`.
`entity` is required: this scaffold is table-backed. `id`, `created_at`, `updated_at` (and
`deleted_at`) are always added; never list them in `fields`.

### Naming rule

From one `domainName` (examples for `order_item`):

| Use | Form | Example |
|-----|------|---------|
| Rust module, folder, table name, test file | snake_case | `order_item`, `src/domains/order_item/`, table `order_item`, `tests/order_item.rs` |
| URL path segment | kebab-case | `/order-item`, `/admin/order-item` |
| Types | PascalCase | `OrderItemService`, `ClientOrderItemRes` |
| Error-code prefix | UPPER_SNAKE | `ORDER_ITEM_NOT_FOUND` |
| OpenAPI `tag`, messages | Korean noun | `"주문 항목"` |

A domain named after a Postgres reserved word (`user`, `order`, `group`) works through SeaORM,
which quotes identifiers, but every raw SQL line and `psql` check must write it as `"user"`.

Field names are snake_case in Rust and the DB; the wire is camelCase via `#[serde(rename_all =
"camelCase")]`. Stop if the name is a Rust keyword (`type`, `mod`, `ref`, ...) or an existing module
under `src/` (`common`, `error`, ...).

### Field types

`type` is the Rust type. Accepted without Cargo changes (the bootstrap enables only `with-chrono`):

| `type` | entity.rs | dto.rs | Request validation |
|--------|-----------|--------|--------------------|
| `String` | `String` | `String` | `length(min = 1, ...)`; a field named `email` or `*_email` gets `email(...)` instead |
| `i16` / `i32` / `i64` | same | same | none unless the caller gives a range |
| `f64` | `f64` | `f64` | none; drop `Eq` from the entity derive (floats are not `Eq`) |
| `bool` | `bool` | `bool` | none |
| `DateTimeUtc` | `DateTimeUtc` | `DateTime<Utc>` | none |

`nullable: true` wraps both sides in `Option<...>` (a missing JSON key becomes `None`). Other types
(Decimal, Uuid, Json) need a sea-orm feature in Cargo.toml: stop and ask before adding one.

## Outputs (contract)

```jsonc
{
  "createdFiles": ["src/domains/coupon/mod.rs", "...", "tests/coupon.rs"],  // relative to the api root
  "registeredIn": ["src/domains/mod.rs", "src/router_groups.rs"],
  "migrationNeeded": true
}
```

`migrationNeeded` is true whenever `entity.rs` was written. This skill never writes the migration.
The caller runs **axum-migration** next with `{ "name": "create_<domain>", "apiRoot": "<api root>" }`.
The entity's doc comment says where the unique constraint lives (plain `UNIQUE`, or a partial unique
index `WHERE deleted_at IS NULL` when soft-deletable), so the migration writer has what it needs.

Until that migration exists, `cargo test` is red. `common::test_db` builds each test schema from
the migrations alone, so both tests in `tests/<domain>.rs` fail with `code: "42P01", message:
"relation \"<domain>\" does not exist"`, and cargo stops at that failing test target. The other
test files stay green. So this skill's own gate is fmt + clippy + build (Procedure step 8); the
tests it writes go green once the migration is applied.

## Procedure

1. **Locate the api root**: the directory whose `Cargo.toml` depends on `axum` and `sea-orm`. It
   is the repo root (standalone) or `apps/api` (monorepo). Every path below is relative to it, and
   every `cargo` command runs from it.
2. **Verify the convention exists**: `src/router_groups.rs`, `src/domains/mod.rs`,
   `src/common/extract.rs`, `src/common/pagination.rs`, `src/error.rs` and `tests/common/mod.rs`.
   If any is missing, the project was not bootstrapped with this convention. Stop and point at
   **axum-bootstrap**; do not invent the layout.
3. **Verify the target is free.** If `src/domains/<domain>/` exists, do not overwrite anything in
   it. Adding a missing interface is fine: write the missing `admin.rs` or `client.rs`, add its
   `pub mod` line to the domain's `mod.rs`, append the response struct (and any repository or
   service method it needs) without rewriting existing items, and register it. That case reports
   `migrationNeeded: false`.
4. **Decide the endpoints** (the default slice; build anything else the caller names with the same
   handler pattern):

   | Interface | Endpoints |
   |-----------|-----------|
   | client | `GET /<path>` list, `GET /<path>/{id}` one |
   | admin | `GET /admin/<path>` list, `POST /admin/<path>` create, `DELETE /admin/<path>/{id}` soft delete (only when `softDeletable`) |

   With client only, `POST /<path>` create moves to `client.rs` (the `user` domain's sign-up is
   that shape). With admin only, there is no get-one endpoint.
5. **Write the files** from `references/templates.md`: `mod.rs`, `entity.rs`, `repository.rs`,
   `service.rs`, `dto.rs`, then `admin.rs` and/or `client.rs`. Entities use the SeaORM 2.0 format:
   `#[sea_orm::model]` above `#[derive(.., DeriveEntityModel)]`. A 1.x-style entity fails with
   ``cannot find type `Relation` in this scope``. A bare `Expr::col(..).eq(..)` in a query needs
   `use sea_orm::ExprTrait` (column methods come from `ColumnTrait`). `///` on a `dto.rs` type or
   field is published as its OpenAPI description, so it is Korean text for the API reader;
   developer notes go in `//`.
6. **Register** in `src/domains/mod.rs` and `src/router_groups.rs` (see Registration).
7. **Write `tests/<domain>.rs`** from the test template in `references/templates.md`.
8. **Gate**, from the api root:
   ```bash
   cargo fmt
   cargo fmt --check
   cargo clippy --all-targets -- -D warnings   # also compiles tests/<domain>.rs
   cargo build
   ```
   The three checks must pass. Do not run `cargo test` as a gate here (see Outputs).
9. If `exportContracts`, run `pnpm codegen:api` from the repo root. It builds the
   `export-openapi` binary and needs no database.
10. **Report** (see Report).

## Templates

[references/templates.md](references/templates.md) has the code for every file and its variants
(soft-deletable, no unique field, one interface only). Read it before writing files. Placeholders
there and below follow the Naming rule table: `{{domain}}` snake_case, `{{path}}` kebab-case,
`{{Domain}}` PascalCase, `{{DOMAIN}}` UPPER_SNAKE, `{{label}}` the Korean noun.

## Handler rules

- Paths are relative: `/{{path}}` and `/admin/{{path}}`. `openapi::mount` nests both groups under
  `/api/v1`; writing `/api/v1` here doubles it.
- `routes!(a, b)` takes handlers that share **one path** (list + create on `/admin/{{path}}`). A
  different path is its own `.routes(routes!(..))` call.
- Every `#[utoipa::path]` has a Korean `tag` (the domain label, the same on both files) and a Korean
  noun-form `summary`. Every 4xx is declared as `body = ErrorBody, description = "<CODE>, ..."`
  listing the codes it can return. The frontend branches on `code`.
- Error codes are `{{DOMAIN}}_<REASON>` (`COUPON_NOT_FOUND`, `COUPON_CODE_TAKEN`); messages are
  Korean. Shared codes (`VALIDATION_FAILED`, `INVALID_BODY`, `INVALID_QUERY`) come from
  `common::extract`.
- No `///` on handler functions unless it is Korean text for the API reader: utoipa publishes it
  as the operation description.
- Register each handler exactly once. Putting the same handler in two `routes!` calls (or merging
  a `routes()` twice) panics at boot: ``Overlapping method route. Handler for `GET /...` already
  exists``.

## Test rules

`tests/<domain>.rs` holds one service test (the service against Postgres, no mocks) and one HTTP
test (`build_app` driven with `oneshot` through `tests/common`).

- Test function names start with `{{domain}}_` and the `test_db("..")` argument is the function's
  own name. Each name becomes a Postgres schema `test_<name>`, so it must be unique across `tests/`
  and at most 58 characters (Postgres cuts identifiers at 63 bytes).
- The exact-JSON assertion on the client response is what proves internal fields stay hidden.
- Keep `each_openapi_document_lists_only_its_own_paths` in `tests/http.rs`. An admin route merged
  into the client group does not panic; that test is what catches it.

## Registration

Three sites exist; this skill touches two of them, and **axum-migration** touches the third
(`migration/src/lib.rs`).

`src/domains/mod.rs`: add `pub mod {{domain}};` (rustfmt keeps the list sorted).

`src/router_groups.rs`: the one list that feeds the router (`build_app`) and the client, admin
and all OpenAPI documents (`openapi.rs`). Add the module to the `use` and one `.merge` per
interface, client routes into `client_routes()` and admin routes into `admin_routes()`:

```rust
use crate::domains::{coupon, user};

pub fn client_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new()
        .merge(user::client::routes())
        .merge(coupon::client::routes())
}

pub fn admin_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new()
        .merge(user::admin::routes())
        .merge(coupon::admin::routes())
}
```

Append new merges at the end. Nothing else registers routes: no `main.rs`, `lib.rs` or
`openapi.rs` edit.

`exportContracts` (monorepo with `packages/contracts/` and root `codegen:api` only): after the gate,
run `pnpm codegen:api` from the repo root so `packages/contracts/openapi.json` and `packages/contracts/src/api.d.ts`
include the new paths.

## Report

Return the output contract, then:

- the endpoints written, with method, full path (`/api/v1/...`) and error codes;
- the gate commands and their result;
- `migrationNeeded: true` with the exact hand-off: run **axum-migration** with
  `{ "name": "create_{{domain}}", "apiRoot": "<api root>" }`, then `cargo test`;
- every guess made (Korean labels, which fields the client sees, validation rules), so the caller
  can correct them.

## Done criteria

- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and `cargo build` pass.
- The domain appears in `src/domains/mod.rs` and in the right group(s) of `src/router_groups.rs`,
  each handler registered once.
- `tests/{{domain}}.rs` has one service test and one HTTP test with unique `test_db` names.
- The output contract is reported, with the **axum-migration** hand-off when `migrationNeeded`.
