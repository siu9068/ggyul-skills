# Phase 14: Agent rules (AGENTS.md)

Phases 1 to 12 put the convention into code only. This phase writes it down at the repo
root, so every agent session in the project starts from the rules, and `convention-audit`
has a file to check the code against. The section holds rules, not explanations: the
reasons stay in this skill's references.

## Where

- `AGENTS.md` at the **repo root** in both layouts, one section between the two marker
  lines below. A sibling bootstrap adds its own section to the same file.
- `CLAUDE.md` at the repo root makes Claude Code load it. If there is none, write one
  holding the single line `@AGENTS.md`. If one exists and does not mention `AGENTS.md`,
  append that line and leave the rest alone.

If `AGENTS.md` exists, keep everything outside the markers. No markers yet: append the
section at the end. Markers present: replace only what is between them, and mark the phase
`skipped` when the text already matches.

## The section

Copy it verbatim and change one line: `Scope` is `apps/api/` in the monorepo and
`the repo root` standalone. The rule sentences start with Always or Never on purpose:
`convention-audit` extracts rules by those words and by the code blocks under them.

````markdown
<!-- axum-api:start -->
## API conventions (Rust, axum + SeaORM)

Scope: `apps/api/`. Paths below are relative to it. For new domains, use the repo’s `api-creator` if installed. Otherwise use `axum-domain-module` for scaffolding. Follow `axum-migration` for schema changes.

### Verify before calling a change done

```bash
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test                                  # needs `docker compose up -d db`
```

Never add `#[allow(...)]`, `rustfmt.toml`, `clippy.toml`, a Makefile, a justfile or cargo
aliases to make these pass.

### Layers: one domain is `src/domains/<domain>/`

| File | Owns | Never contains |
|------|------|----------------|
| `entity.rs` | the SeaORM table model, columns only | logic |
| `types.rs` | the domain's enums | |
| `repository.rs` | every query on the table | a stored connection, a trait |
| `admin_service.rs`, `client_service.rs` | one interface's use-cases, domain rules, error codes, transactions | queries (`Entity::find`, `Column::`), a branch on who is calling |
| `service.rs`, optional | non-trivial logic both services share | a one-line repository call |
| `admin_dto.rs`, `client_dto.rs` | one interface's request and response types | entity types sent as a response |
| `admin.rs`, `client.rs` | one interface's handlers and their `routes()` | domain rules, repository calls |

### Handlers

Always read input with the extractors in `crate::common::extract`. Never use axum's own
`Path`, `Query` or `Json` as an extractor: their rejections are not the error body.

```rust
// Never
Path(id): Path<i64>
Query(page): Query<PaginationQuery>
Json(req): Json<CreateCouponReq>
// Always
ApiPath(id): ApiPath<i64>
ValidatedQuery(page): ValidatedQuery<PaginationQuery>
ValidatedJson(req): ValidatedJson<CreateCouponReq>
```

- Always call the handler's own interface service: `admin.rs` calls `admin_service.rs`,
  `client.rs` calls `client_service.rs`. Never call a repository or build a query in
  `admin.rs` or `client.rs`.
- Never pass an `is_admin` flag or branch on the caller in a service. A rule only one
  interface has lives in that interface's service.
- Always give every handler a `#[utoipa::path]` with a Korean `tag` and `summary`, and
  declare each 4xx as `body = ErrorBody, description = "<CODE>"`.
- Always set `operation_id = "<interface>_<verb>_<domain>"` (`admin_list_user`,
  `client_get_user`). Without it the id is the function name, admin and client both have
  `list`, and the generated `api.d.ts` gets a duplicate identifier.
- Always write route paths relative: `/coupon`, `/admin/coupon`. Never start a route
  `path` with `/api/v1` in a domain file.
- Always register a domain's routes in `src/router_groups.rs`, client routes in
  `client_routes()` and admin routes in `admin_routes()`. Never register routes in
  `lib.rs`, `main.rs` or `openapi.rs`.

### Repository, service, transactions

Always pass the connection to a repository function. Never store it in the repository.

```rust
// Never
pub struct CouponRepository { db: DatabaseConnection }
pub async fn find_by_id(&self, id: i64) -> Result<Option<Model>, DbErr>
// Always
pub struct CouponRepository;
pub async fn find_by_id(db: &impl ConnectionTrait, id: i64) -> Result<Option<Model>, DbErr>
```

- Never define a repository trait or a mock. Tests run on a real Postgres.
- Always open a transaction in the service when a use-case writes more than once, and
  pass the same `&txn` to every repository call.
- Inside a transaction, always reach another domain's table through that domain's
  repository. Never call another domain's service there.
- Always set `updated_at` in every update. Always filter soft-deleted rows in the
  repository's `active()` and nowhere else.

### Errors and logging

- Always return `Result<_, AppError>` from handlers and services. Domain error codes are
  uppercase `<DOMAIN>_<REASON>` constants in the service, with a Korean message.
- Never call `unwrap()`, `expect()` or `panic!` in `src/domains/`. A failure that is not a
  database error goes through `.map_err(AppError::internal)?`.
- Never use `println!` or `eprintln!` in request code. Always log with `tracing`.

### DTOs and types

- Always put `#[serde(rename_all = "camelCase")]` on every DTO.
- `///` on a `ToSchema` type or field is published as its OpenAPI description: always
  write it in Korean. Developer notes go in `//`.
- A field with a fixed set of values is always an enum in `types.rs`. Never a `String`.

### Config and database

- Never call `std::env::var` outside `src/config.rs` and `migration/src/main.rs`.
- Always keep one `.env`, at the repo root. Never name a variable `PORT`, `HOST`, `SECRET`
  or `DEBUG`: the api's port is `API_PORT`.
- Always change the schema with a migration in `migration/`. Never run migrations when the
  app boots.
- Always create time columns with `timestamp_with_time_zone...` helpers. Never use
  `table_auto()`, `timestamps()` or `timestamp(...)`.

### Tests

- Always get the database with `tests/common::test_db("<the test function's name>")`.
- Never delete or weaken `each_openapi_document_lists_only_its_own_paths` or
  `operation_ids_are_unique_across_client_and_admin` in `tests/http.rs`.
<!-- axum-api:end -->
````

Every rule above restates a decision made in another reference of this skill or in
`axum-domain-module`; when one of those changes, change the line here too.

## Gate

From the repo root: `grep -c 'axum-api:start' AGENTS.md` and `grep -c 'axum-api:end'
AGENTS.md` both print 1, the `Scope` line names the layout's api root, text that was in
`AGENTS.md` before is still there, and `grep -c '@AGENTS.md' CLAUDE.md` prints 1 or more.
