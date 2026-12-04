# Discovery Checklist — building the Project Recipe

This is the catalog of what the generated `api-creator` needs to know about the target project. Fill a
**Discovery Profile** with one entry per field below. For each field record: the **value**, the
**evidence** (`file:line` you read it from), and a **status**. The skill defines four
(`detected` / `uncertain` / `assumed` / `N/A`); read its Gate B1 step 4 list rather than this
parenthesis, and note that `N/A` and `assumed` are not the same thing — `assumed` means a real choice
exists and nobody has made it, `N/A` means there is no choice to make, and only the first is interviewed.

Read economically. The whole profile should come from: the structure snapshot + config files + **one
representative existing feature** read end-to-end. If two fields disagree, trust the code you actually
read over the config.

**When a field can't be pinned from code, it becomes an interview question at Gate B2 — not a silent
guess.** Frame it well: give the 2–3 real candidates you actually saw (or, if none exist, the stack's
common conventions), put the most-likely one first as the recommended default, and state in one line why
it's undetermined. Good: *"Auth — the sample endpoint has none; options: (a) no auth [default], (b) a JWT
guard like `X`, (c) other."* Bad: a free-text *"what's your auth?"* with no options. Only undetermined
fields get interviewed — never re-ask something you already proved from code.

Conversely, if a field has **zero evidence AND zero real alternatives to choose between** — the feature
simply never needed it (no relation to eager-load, no nullable field, no multi-write transaction, no
static route to order) — mark it `N/A: none` and skip it. Do not turn an unexercised edge case that has
one obvious universal default into a question. **Interview genuine decision forks, not absences** — on a
small/early repo this is the difference between 3 sharp questions and a wall of 10.

## How to pick the representative feature

Find one existing resource/domain that already goes through the full request→persistence stack and has a
test. Prefer a recently-touched, medium-complexity one (a plain CRUD resource beats the most complex
aggregate in the repo). Read every layer of that ONE feature. This single example is the backbone of the
recipe — most fields below are filled from it.

---

## 1. Stack & tooling

| Field | Where to look |
|-------|---------------|
| Language + version | `package.json`, `go.mod`, `pyproject.toml`, `pom.xml`, `build.gradle`, `Cargo.toml` |
| Framework | dependencies + entrypoint (`main.ts`, `main.py`, `main.go`, `main.rs`, `Application.java`) |
| **Framework major version** | the core package's declared range in the manifest — `@nestjs/core` in `package.json`, `fastapi` in `pyproject.toml`, the module path in `go.mod` — reduced to its major, with `file:line`. Record it as framework + major (`NestJS 12`); it is `detected` from the manifest only, never from memory or from the newest release. The generated pair speaks this major's dialect and no other. When the manifest gives only a floor (`fastapi>=0.115`) with no lockfile, or the framework is 0.x, there is no major to lock: record the floor as written (`FastAPI ≥0.115, floor, no lockfile`) and let the rule reduce to "use only APIs the repo's own code demonstrably uses" — do not install anything to find out what resolves, and do not rewrite the line on a re-run. A framework that has never changed idioms across its one major (Gin v1) is recorded as `Gin v1` and needs no idiom table. Cargo is the exception to the 0.x clause: it reads `axum = "0.8"` in `Cargo.toml` as `>=0.8.0, <0.9.0`, so the minor is locked and is recorded as `Axum 0.8`. Record the ORM the same way when the manifest declares one (`sea-orm = "2.0…"` → `SeaORM 2`); it lands in the first line of §8's Persistence field |
| Package/build manager | lockfile (`pnpm-lock.yaml`, `poetry.lock`, `go.sum`, `Cargo.lock`, …) |
| Monorepo tool (if any) | `nx.json`, `turbo.json`, `lerna.json`, workspaces field, `go.work`. A Cargo `[workspace]` whose members are the api crate and its `migration` crate is still a single app |
| Test runner | test config + a real test file |

> **Version-sensitive idioms — check the code, do not assume from the major.** A new major adds APIs
> and removes others, and a project on it may still use the old style where it is still supported. For
> NestJS, read each row off the representative feature and the config, and record which one the project
> uses; it lands in the recipe field named in the last column, never in a list of its own.
>
> | Idiom | 11 and earlier | 12 | Where to look → lands in |
> |---|---|---|---|
> | Request validation | class-validator + class-transformer | Standard Schema (`@Body/@Query/@Param({ schema })` + `StandardSchemaValidationPipe`); class-validator still supported | the feature's DTOs, `main.ts` global pipes → §6 |
> | Test runner | jest + ts-jest | vitest is the new-project default; jest still possible | `jest` key / `vitest.config.*`, the test script → §10b |
> | Module format | CommonJS | ESM-only packages: `"type": "module"`, `module: nodenext`, `.js` import specifiers | `package.json` `type`, tsconfig `module`, one import line → §4 wiring |
> | Lint tool | eslint | oxlint is the new-project default | the lint script → §10 |
> | Health indicator (only if terminus is installed) | `HealthIndicator` / `HealthCheckError` | `HealthIndicatorService`; the legacy pair is removed | the health module → §4 primitives, else `N/A` |
>
> Other frameworks: same test — framework + major from the manifest, then check the code for the idioms
> that major changed. The generated skill carries one rule from all of this: follow the installed
> major's idioms; never suggest an API from a newer major, never use one this major removed.

## 2. App / module inventory

| Field | Where to look |
|-------|---------------|
| Top-level apps/services | the apps/services dir, or single-app root |
| How domains/features are grouped under an app | the representative feature's parent path |
| Shared/library packages | `libs/`, `packages/`, `internal/`, `pkg/`, `common/` |

> Many backends are a **single service**, not a multi-app monorepo (one `cmd/api`, one `src/`, one
> `app/`). That is normal — record "single app" and move on; do not invent app names to fill this section.

## 3. Layer architecture (**the most important section**)

Identify the layers a new resource passes through, **and their dependency order** (outermost request
handler → innermost persistence). This drives the exploration order, the TDD sequence, and the mock
table in the generated skill. Examples of what "layers" look like per stack — detect the real ones, do
not assume:

- NestJS: `Controller → Service → Repository → DTO → Exception`
- Spring: `Controller → Service → Repository → DTO/Entity → Exception`
- FastAPI: `Router → Service → Repository/CRUD → Schema(Pydantic) → Exception`
- Go (clean-ish): `Handler → Service/UseCase → Repository → Model/DTO → error types`
- Rust/axum: `Handler → Service → Repository → Entity/DTO → Error`
- Express/TS: `Route/Controller → Service → Repository/Model → DTO → Error`

| Field | Value |
|-------|-------|
| Ordered layer list | e.g. `Handler, Service, Repository, DTO, Error` |
| The TDD build order (which layer's test is written first) | usually innermost-first: Exception/Error → DTO → Repository → Service → Controller |
| For each layer: what it depends on / what to mock in its test | e.g. Service mocks Repository |

## 4. Base classes & shared primitives

What every new file is expected to extend or reuse. Missing entries are fine (write "none").

**Registration / wiring** is the first row to read, because it is the one the compiler will not catch:
what does this project do to make a *new* resource reachable? A NestJS `*.module.ts` plus its
`app.module.ts` entry, a FastAPI `include_router`, a Gin route registration, an axum route plus its OpenAPI
path in one router file (`src/router_groups.rs`), a Spring `@Configuration`.
Name the file that must be created and the file that must be edited, with `file:line` evidence from the
representative feature. That answer fills `{{MODULE_RULES}}` and earns wiring its step in the build
sequence (generation-guide §2, "Wiring is not a layer").

| Field | Examples to look for |
|-------|----------------------|
| Base repository / data-access base | `BaseRepository`, a generic DAO, a `crud_base` |
| Base entity / model | timestamp/audit base, soft-delete base |
| Pagination primitive | request DTO + result wrapper |
| Response/result wrapper | envelope type, `Result[T]`, success wrapper |
| Test helpers / factories | mock repo factory, testing module builder |
| Import aliases | `@acme/...`, `@app/...`, module path aliases |
| **Cross-cutting primitives** | guards / middleware, pipes / validators, interceptors, decorators, exception filters, shared exception classes, formatting/date/slug utils — **with a rough usage count each** (`grep -rlw <Symbol> src \| wc -l`) and **house vs framework-provided** |

> The usage counts are load-bearing, not decoration: the generated skill's §5.4 ladder puts "already in
> this codebase" above "the framework does it", and a primitive with 0 uses is a candidate for exactly
> this endpoint, not dead code. The house/framework split stops `test-checker` from proposing to merge
> two framework pipes. **Do the counts once, not twice.** The snapshot's §8 produces them, so at Gate B1
> — where the snapshot has not been installed yet — run the `grep -rlw` above only for the handful of
> primitives you need to decide a Gate B2 question; leave the full inventory to §8 at Gate B3. Then
> cross-check §8 against the representative feature — a guard the feature imports that §8 did not list means the script's shared
> folder list needs this repo's folder added.

## 5. Auth / authorization pattern

| Field | Where to look |
|-------|---------------|
| Authentication mechanism | guard/middleware/dependency on the representative controller. Status rule: a mechanism exists in the repo but the sample endpoint lacks it → `uncertain` (interview: which endpoints get it); no mechanism anywhere in the repo → `N/A`, recorded as "none — new endpoints are public; adding auth is a Gate 1 decision", not an interview — `api-creator` never introduces an auth stack |
| How an endpoint declares "requires auth" | decorator/guard/dependency usage |
| Authorization / role model (if any) | role guards, permission decorators, policy checks |
| Per-app differences | different guards per app/service |
| Public endpoint convention | how "no auth" is expressed |

> **An unguarded admin group is a Finding, not the public convention.** When the repo has an auth
> mechanism and an admin or back-office route group still has none (often the bootstrap's seed
> domain, written before auth existed), list it in the Findings with `file:line`. Do not record it
> as "admin endpoints are public" in the Auth rules: the generated skill copies its neighbours, so
> the next admin endpoint would ship public too. The Auth rules say instead that a new endpoint in
> that group gets the auth check, and name the existing gap as an open Finding. A role model that does
> not exist yet is the same kind of gap: "any logged-in user reaches admin" is a Finding, not a rule.

## 6. DTO / serialization conventions

| Field | Where to look |
|-------|---------------|
| Request validation approach | class-validator / Pydantic / struct tags / bean validation |
| Response mapping pattern | `static from()` / serializer / mapper / manual — **capture the exact idiom** |
| External vs internal naming | snake_case JSON vs camelCase code, `@Expose({name})` etc. |
| API doc decorators | `@ApiProperty`, OpenAPI schema, swaggo annotations |
| Nullable/optional field handling | how nullable fields are declared for docs |
| Nested/validation composition | `@ValidateNested`, nested schemas |

## 7. Exception / error handling

| Field | Where to look |
|-------|---------------|
| Custom exception/error class pattern | domain exception classes + a base |
| Error response shape | `{status_code, error, message}` or similar |
| Doc registration of errors | `@ApiErrorResponses`, OpenAPI responses |
| Where exceptions live | per-domain vs shared |

## 8. Persistence / CUD conventions

| Field | Where to look |
|-------|---------------|
| Create/update/delete idiom | audit helper methods, ORM save, soft-delete |
| Soft delete vs hard delete | `deleted_at`, `softDelete()` |
| Transaction boundary | `@Transactional`, unit-of-work, `db.Transaction` |
| Audit fields | who/when tracking, and whether it is manual or automatic |
| N+1 / eager-loading convention | relations, joins, `select_related` |
| **Migration tooling** | `migrations/` dir, `alembic.ini`, `schema.prisma`, `db/migrate/`, a `migration/` crate on `sea-orm-migration`, or **none** |
| **Migration generate command** | the project's real script (`pnpm migration:generate`, `alembic revision --autogenerate`, `make migrate-create`, `sea-orm-cli migrate generate <name>`) — from scripts/Makefile/CI, never invented. Record the apply command beside it when it is not the generator (`cargo run -p migration -- up`) |
| **Is generation live-DB-dependent?** | diff-against-DB (TypeORM, Alembic autogenerate) vs declarative-only (Prisma) vs scaffold-only (`sea-orm-cli migrate generate` writes an empty migration whose body is written by hand) — decides whether a running DB is a prerequisite |
| **Is there a dedicated migration skill/runbook?** | **`<target>/.claude/skills/*-migration/` only**, or a documented in-repo procedure. A *plugin* skill (`backend:nestjs-migration`, `backend:fastapi-migration`, `backend:axum-migration`) does **not** count — see generation-guide §2b, which installs it as a sibling instead |

A new endpoint often needs a new table or column. Capture this even when the reference feature
didn't add one — otherwise the generated skill has no defined path for schema changes and will
improvise one at implementation time. If the project has no migration tooling at all, record
`none`; that is a valid answer and the generated skill will say so instead of inventing a step.

## 9. Folder layout for a NEW resource

Write the exact path template a new resource should follow, derived from the representative feature.
Example (NestJS): `apps/{app}/src/domains/{domain}/{repositories,v1/{controllers,services,dto,exceptions}}`.
Capture the file-naming convention too (`*.controller.ts`, `*_service.py`, `handler.go`, …) and the
test-file naming (`*.spec.ts`, `test_*.py`, `*_test.go`, `tests/*.rs` or an inline `#[cfg(test)] mod tests`).

## 10. Verification commands (**must be real, runnable**)

Pull these from the project's scripts/Makefile/CI — do not invent them.

| Field | Examples |
|-------|----------|
| Lint | `pnpm lint`, `ruff check`, `golangci-lint run`, `./gradlew check`, `cargo clippy --all-targets -- -D warnings`, `cargo fmt --check` |
| Type check | `tsc --noEmit`, `mypy`, `go vet`, or none where the build is the type check (`cargo build`) |
| Unit test (+ coverage) | `pnpm test`, `pytest --cov`, `go test ./...`, `cargo test` |
| Smoke / boot check | app boot / healthcheck script, if any |
| Build | `pnpm build`, `go build`, `./gradlew build`, `cargo build` |
| Coverage targets | the numbers the project holds itself to (e.g. line/func 100%) |

> If no coverage threshold is configured anywhere (no test-config gate, no doc), write "none configured"
> and mark it `assumed`. Not `uncertain`: that status means the code shows two or three plausible
> candidates, and here it shows none — an absence to record, not a fork to interview (the preamble's
> "Interview genuine decision forks, not absences"). `assumed` still lands in the Gate B2 recap as an
> auto-decision, so nothing is hidden; it just does not become a question. Never fill a number from
> memory — a fabricated target is worse than an honest "none". The same holds for a smoke script: "if
> any" means a project without one drops smoke from every place the verify chain is written out
> (generation-guide's `{{VERIFY_SEQUENCE}}` bullet lists them), not just from the slot.

## 10b. Test convention (feeds BOTH api-creator's TDD section AND test-checker)

How the project tests — the **shared** input for the generated `api-creator`'s quality rules and the whole
of `test-checker`. The generated skills must **match** this, not exceed it. Read the representative
feature's test file(s) + test config.

> **Defects are not conventions — keep a separate list.** Some of what you read is not how this project
> does things, it is something that went wrong: a feature that skips the guard, a doc that describes an
> intention nobody follows. Do not fix it, do not copy it into the recipe. Keep a **Findings** list beside
> the profile — what you saw, `file:line`, and which recipe field it touches — and report it in the Gate
> B3 Brief under its own heading, so a defect never gets promoted into a house rule by the next reader.
>
> **Where a convention doc and the code disagree, the code wins — for every field here, not just the
> test bar.** The bar is the usual case ("doc says test every layer, the suite covers one"), but the same
> rule settles mock style, assertion style, and fixture shape: a doc claiming "the spec uses a hand-built
> mock repository" against a spec that instantiates the real one is describing an intention, not a
> convention. Record what the code does, and put the disagreement in the Findings list.

| Field | Where to look |
|-------|---------------|
| Test framework + runner | Jest / pytest / go test / JUnit+Mockito / RSpec / cargo test (`#[tokio::test]`) |
| Which layers have tests | all layers, or mainly the service/business layer? |
| Test-file naming + location | `*.spec.ts` beside source / `tests/` mirror / `*_test.go` |
| Test helpers / factories / setup | module-builder, mock-repo factory, fixtures, `beforeEach` idiom |
| Mock strategy per layer | what each layer's test mocks (this also lives in api-creator's quality rules) |
| **Assertion idiom** | what a failing case is actually asserted on — the thrown exception/error **class**, an error code/enum, a status code, a message. Quote one real line, opened and copied rather than recalled — in the eval fixture that line is
`orders.service.spec.ts:17`, a **synchronous** `expect(() => …).toThrow(Class)`, so do not carry an
`await … .rejects` shape into a suite that has none. Nothing else in the recipe may contradict it |
| Mock-data / casting rules | factory vs static JSON; typed-mock vs `as any`; framework-boundary casts |
| Type-check command (pre-test) | `tsc --noEmit -p …`, `mypy`, `go vet`, or none |
| Test / coverage command | (from §10) |
| Coverage policy | same field as §10 — decide once, don't double-count or double-ask |
| ORM query-shape testing | only if the data layer uses an ORM with raw/QueryBuilder queries: is there a mock-based query-shape test idiom? |
| E2E setup (optional) | E2E harness / story base / type-gen command — carry only if present |

> If the reference feature tests only the service layer, the generated skills must say so: per-layer TDD
> stays the default *offer*, but the "every file needs a matching test" mandate is set to the project's
> real bar. Otherwise the generated skills contradict the one example they point to as source of truth.
>
> **Doc-vs-practice tie-breaker:** when a convention doc (`CONVENTIONS.md`/`CLAUDE.md`) says "test every
> layer" but the actual suite covers only one, **trust the code** for the test bar (use the real suite),
> keep the doc's layer *order* for build sequencing, and note the gap in Appendix A so the team sees it.

## 11. Route / URL conventions

| Field | Where to look |
|-------|---------------|
| Versioning | `version: '1'`, `/v1/` prefix, header versioning |
| Resource naming | plural nouns, kebab/snake path segments |
| Route registration order rules | static-before-dynamic gotchas |

## 12. Forbidden patterns / house rules

Anything the project's own docs (`CONVENTIONS.md`, `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`,
`.cursorrules`) explicitly forbid or mandate — carry these verbatim into the generated skill's Appendix A.
These are gold: they encode hard-won conventions no amount of code-reading reveals. Record which file(s)
you read, by name, or "none" — `{{RECIPE_PROVENANCE}}` names them.

---

## Greenfield fallback

If there is no representative feature (empty/new repo):

1. Detect the stack (section 1) — that much is always possible from config.
2. Mark **every** convention field `assumed` — sensible framework defaults for the detected stack (layer
   order, common base patterns, standard verify commands).
3. At Gate B2, **interview** each assumed field (framework default as the recommended option) instead of
   presenting a wall of assumptions for blanket approval — the user decides each one, or accepts the
   batch of defaults in one go.
4. Note in the generated skill's Appendix A that conventions are provisional and should be revisited
   after the first real feature lands.
