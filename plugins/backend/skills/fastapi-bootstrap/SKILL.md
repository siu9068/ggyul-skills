---
name: fastapi-bootstrap
description: >-
  Bootstrap a brand-new FastAPI backend from scratch following the house convention: FastAPI +
  uvicorn + SQLAlchemy 2.0 async + Alembic (PostgreSQL), Admin/Client dual-interface domain
  packages, fail-fast pydantic-settings env validation, multi-doc OpenAPI, uv for dependencies.
  Works standalone (uv project) or as apps/api in an existing monorepo. Use whenever the user
  wants to start/set up/scaffold a new FastAPI or Python backend with this stack: "fastapi 프로젝트
  세팅해줘", "새 파이썬 백엔드 만들어줘", "이 컨벤션대로 파이썬 API 서버 만들어줘", "bootstrap a FastAPI service", "set up the
  api app with SQLAlchemy and Alembic", "scaffold an async FastAPI + Postgres project". Do NOT use
  this for: adding a domain to an already-bootstrapped project (use fastapi-domain-module),
  generating a migration (use fastapi-migration), a NestJS/TypeScript backend (use
  nestjs-bootstrap), a Next.js frontend (use nextjs-bootstrap), or an AWS-serverless FastAPI on
  Lambda + API Gateway (the `bootstrap` skill's fastapi-aws-serverless template).

---

# FastAPI Bootstrap (async SQLAlchemy + Alembic, dual-interface)

Orchestrates a full project scaffold from the house convention. This file is the
**control flow**: run the phases in order, pass each phase's **gate**, and stop
(don't cascade) on failure. The actual file contents for each phase live in
`references/*.md` — read the referenced file at the top of each phase, then write
the files. Only phase 12 delegates to other skills; the rest you execute inline.

The phase numbers deliberately match `nestjs-bootstrap`, so the two conventions
can be read side by side when a team runs both stacks.

## Operating principles

- **Sequential with gates.** Do phases 0 to 14 in order. Each phase ends with a gate;
  only advance when it passes. Later phases depend on earlier ones (you can't wire
  `create_app()` before settings exist).
- **Idempotent.** Before writing, check whether the artifact already exists. If it
  does and matches the convention, mark the phase `skipped` and continue.
  Re-running this skill on a half-built project should finish it, not clobber it.
- **Fallback = stop + report, never fake.** If a gate fails (dependency resolution
  error, destructive migration, app won't boot), do NOT proceed to dependent
  phases. Report the failing phase, the exact error, and the smallest next action.
  A half-scaffold the user can see beats a "done" that doesn't boot.
- **Confirm destructive/outward actions.** Creating files in an empty target is
  fine to proceed. Overwriting existing non-trivial files, or running
  `docker compose` / installs, should be surfaced before running if the user hasn't
  already said "just do it".

## Checklist (drive this as your todo list)

| # | Phase | Reference | Gate | Delegates |
|---|-------|-----------|------|-----------|
| 0 | Preflight | — | `uv` present, newest stable Python resolved (`PY`), layout decided | — |
| 1 | Layout | `references/layout.md` | `pyproject.toml` + `app/` package + (monorepo) `packages/contracts/` | — |
| 2 | Dependencies | `references/dependencies.md` | `uv sync` exits 0, `uv.lock` written | — |
| 3 | Tooling | `references/tooling.md` | ruff + mypy(strict) + pytest config present (checks deferred — `app/` is still empty) | — |
| 4 | Settings | `references/settings.md` | `Settings` (`extra="ignore"`, `env_file` → repo root) + `Stage` enum + **repo-root** `.env.example` exist and agree both ways | — |
| 5 | Persistence | `references/persistence.md` | engine/sessionmaker + `CoreBase`/`SoftDeletableBase` + `base.py` + alembic `env.py` | — |
| 6 | App bootstrap | `references/bootstrap-app.md` | `create_app()` (§ order) + lifespan + `router_groups.py` | — |
| 7 | Observability | `references/observability.md` | 3 exception handlers + `/health` (DB ping) + structlog + request-id | — |
| 8 | OpenAPI | `references/openapi.md` | `/docs/{client,admin,all}` filtered from the shared arrays, behind `is_local_like` | — |
| 9 | Common | `references/common.md` | `PaginationParams` + `PaginatedResponse[T]` + `CamelModel` | — |
| 10 | Infra | `references/infra.md` | Dockerfile + docker-compose + `.dockerignore` | — |
| 11 | Test setup | `references/testing.md` | pytest config + `conftest.py` with ASGI + rollback fixtures | — |
| 12 | First domain | — | domain files created + registered in shared arrays | **Skill: backend:fastapi-domain-module**, then **Skill: backend:fastapi-migration** |
| 13 | Verify | — | app boots, `/api/health` green, `/docs` loads, checks pass | — |
| 14 | Agent rules | `references/agent-rules.md` | repo-root `AGENTS.md` holds the `fastapi-api` section once, earlier text kept; `CLAUDE.md` imports it | |

Create one todo per phase so progress is visible and resumable.

## Phase notes (flow control + gates)

**0 · Preflight.** Confirm `uv --version`. The scaffold targets the **newest stable
Python**, resolved now and not from memory (Python has no LTS line; a new minor ships
every October):

```bash
PY=$(uv python list | grep -oE '^cpython-3\.[0-9]+\.[0-9]+-' | head -1 | cut -d- -f2 | cut -d. -f1,2); PY=${PY:-3.15}
```

The pattern skips pre-releases and free-threaded builds; `3.15` is the offline fallback
(newest stable on 2026-12-01). uv downloads that interpreter for the project by itself, so
the system `python` does not matter and nothing has to be installed by hand. Five places
take the value, and every `3.15` / `py315` in the references stands for it:
`requires-python` and `.python-version` (layout.md), ruff's `target-version` and mypy's
`python_version` (tooling.md), and both Dockerfile stages (infra.md). The syntax floor of
the code itself is 3.12 (PEP 695 generics, `StrEnum`). A repo that already has a
`pyproject.toml` keeps its `requires-python`: report it when it sits below `PY`.

Decide the layout: a **standalone**
uv project at the repo root, or **`apps/api`** inside an existing monorepo. Look
before asking — an existing `pnpm-workspace.yaml` or `apps/` directory answers it.
The choice changes phase 1 and the contracts export in phase 8, nothing else; Python
dependencies are managed by uv either way and are never registered in a pnpm
workspace. Gate: toolchain present + layout agreed.

**1 · Layout.** Read `references/layout.md`. Write `pyproject.toml` (project
metadata, `requires-python`, hatchling backend) and create the `app/` package tree
plus `tests/`. In monorepo mode also create `packages/contracts/` as the destination
for generated TypeScript types (phase 8). Gate: `pyproject.toml` parses and the
package tree exists.

**2 · Dependencies.** Read `references/dependencies.md`. Add the runtime bundle and
the dev group, then `uv sync`. The bundle pins **`asyncpg`** (the async driver —
`psycopg2` cannot back an async engine) and **`greenlet`** (SQLAlchemy's async
bridge; on some platforms it is not pulled in transitively and every query dies with
`MissingGreenlet`). No package carries a hand-written version: `uv add` takes the newest
that resolves together and writes the floors itself. Gate: `uv sync --no-build --no-install-project`
exits 0 (every dependency has a wheel for `PY`; if one does not, step `PY` down one minor,
dependencies.md), then plain `uv sync` exits 0 and `uv.lock` exists. *Fallback:* on a
resolution failure, surface the resolver error and stop — every later phase imports
these.

**3 · Tooling.** Read `references/tooling.md`. Write the `[tool.ruff]`,
`[tool.mypy]`, and `[tool.pytest.ini_options]` sections into `pyproject.toml`.
Gate: the sections exist. Do **not** run `mypy` or `pytest` here — `app/` has no
modules yet, so mypy reports nothing useful and pytest exits 5 (no tests collected).
The real type/lint/test gate is the phase 13 verification, because `create_app()`
in phase 6 forward-references files written in phases 7–9.

**4 · Settings.** Read `references/settings.md`. Write `app/core/config.py`
(`Settings(BaseSettings)` with nested database settings), `app/core/stage.py`
(`Stage` StrEnum + `is_local_like`), and `.env.example`. Gate: files present, and
every key in the schema appears in `.env.example`. *Fallback:* if the user hasn't
provided real values, `.env.example` documents them and `.env` stays uncommitted —
don't invent secrets.

**5 · Persistence.** Read `references/persistence.md`. Write `app/db/base_class.py`
(`Base` with the naming convention, `CoreBase`, `SoftDeletableBase`),
`app/db/base.py` (the model re-export module), `app/db/session.py` (async engine +
`async_sessionmaker` + `get_session` dependency), `alembic.ini`, and
`app/db/migrations/env.py`. Gate: `env.py` imports `app/db/base.py` for
`target_metadata` and the naming convention is attached to `Base.metadata` **before**
any model is defined — retrofitting it later means every existing constraint has the
wrong name and the next autogenerate tries to rename all of them.

**6 · App bootstrap.** Read `references/bootstrap-app.md`. Write `app/main.py` with
`create_app()` in the documented order (settings → logging → FastAPI with default
docs disabled → middleware → exception handlers → routers from the shared arrays →
OpenAPI docs behind the stage guard), the `lifespan` context manager (engine
create/dispose), and `app/router_groups.py` with empty `CLIENT_ROUTERS` /
`ADMIN_ROUTERS` for domain modules to fill. Gate: the three artifacts exist and
`router_groups.py` is the only place routers are listed.

**7 · Observability.** Read `references/observability.md`. Write the exception
handlers (`HTTPException`, `RequestValidationError`, catch-all `Exception`) that
normalize every error to one envelope with a machine-readable `code`, the
request-id middleware, structlog configuration, and `app/health.py` with a real DB
ping. Gate: handlers registered in `create_app()`, `/api/health` reachable.

**8 · OpenAPI.** Read `references/openapi.md`. Write `app/openapi.py` building the
Client/Admin/All documents from the same shared arrays `create_app()` mounts, served
at `/docs*` only when `is_local_like(stage)`. In monorepo mode also add the
`export-openapi` CLI command and the codegen script. Gate: the doc builder reads
`CLIENT_ROUTERS`/`ADMIN_ROUTERS` — no second registration path.

**9 · Common.** Read `references/common.md`. Write `app/common/schemas.py`
(`CamelModel`, generic `PaginatedResponse[T]`) and `app/common/pagination.py`
(`PaginationParams` dependency, `PageMeta`). Gate: `PaginatedResponse[T]` is generic
over the item schema so each domain reuses it without subclassing.

**10 · Infra.** Read `references/infra.md`. Write the multi-stage `Dockerfile`,
`docker-compose.yml` (app + pinned `postgres:16`), and `.dockerignore`. **If a root
`docker-compose.yml` already exists** (a sibling app's bootstrap wrote it), merge into
it — add only the missing service, reuse its `db`, never rewrite it wholesale (infra.md
→ "Merging into an existing root `docker-compose.yml`"). Gate:
`docker-compose.yml` is at the **repo root** (monorepo: one level above `apps/api`,
with `context: apps/api`), images are version-pinned (no `latest`), the container
runs as non-root, pre-existing compose services survive with no host port bound twice,
and the built image starts without the uv cache.

**11 · Test setup.** Read `references/testing.md`. Write `tests/conftest.py` with the
transactional session fixture and the httpx ASGI client fixture. Gate: `uv run
pytest` collects the config (0 tests collected is fine at this point).

**12 · First domain.** Delegate — do not hand-write the domain:
1. `Skill(backend:fastapi-domain-module)` with
   `{ domainName: <chosen>, interfaces: ["admin","client"], model: {...}, exportContracts: <monorepo> }`.
   Take its output; confirm the routers were registered in `router_groups.py` and
   the model was re-exported from `app/db/base.py`.
2. If it returns `migrationNeeded: true`, `Skill(backend:fastapi-migration)` with
   `{ name: "create_<domain>" }`. Honor every verdict it can return:
   - `safe` → continue to phase 13.
   - `needs-review` → **stop** and surface `destructiveOps` before applying anything.
   - `no-changes` → treat as a defect, not a success. A model was just created, so
     "nothing to migrate" means Alembic cannot see it — almost always a missing
     import in `app/db/base.py`. Fix that, then re-run the migration step.
Where the runtime has no `Skill(...)` call, read that sibling skill's own `SKILL.md` in this
plugin and follow it inline with the same inputs.
Gate: domain files exist, arrays updated, and a reviewed migration file exists.

**13 · Verify.** The run gate — prove it actually runs, don't just assert it:
```bash
uv sync
docker compose up -d db      # from the repo root — where compose lives
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port "${API_PORT:-9999}"
```
Then check: `GET /ping` → `pong`; `GET /api/health` returns a status object with a
**real** database check (not a hardcoded `{"status":"ok"}`); `GET /docs` loads and
`/docs/admin` shows only admin routes; a seeded list route (e.g. `/api/v1/user`)
returns `{"data": [...], "pagination": {...}}` with **camelCase** keys; and
`uv run pytest`, `uv run mypy app`, `uv run ruff check` all pass. Report which
checks passed with evidence. *Fallback:* if boot fails, report the traceback and the
phase most likely responsible — do not claim completion. (Common first-boot
failures: a missing env var caught by settings validation, or `MissingGreenlet` from
a missing `greenlet` install.)

**14 · Agent rules.** Read `references/agent-rules.md`. Write its section into the
repo-root `AGENTS.md` between the `fastapi-api` markers (append to an existing file,
replace only between existing markers), with `Scope` set to the layout's api root, and
make sure the repo-root `CLAUDE.md` holds `@AGENTS.md`. This is what later agent sessions
and `convention-audit` read: the convention is otherwise visible in code only. Gate: both
markers appear once, whatever was in `AGENTS.md` before is still there, `CLAUDE.md`
imports it.

## Delegation contracts (quick reference)

```jsonc
// → fastapi-domain-module
{ "domainName": "user", "interfaces": ["admin","client"],
  "model": { "softDeletable": true, "fields": [...] }, "exportContracts": true }
// ← returns
{ "createdFiles": [...], "registeredIn": "app/router_groups.py", "migrationNeeded": true }

// → fastapi-migration  (only if migrationNeeded)
{ "name": "create_user", "apiRoot": "apps/api" }
// ← returns
{ "migrationFile": "...", "verdict": "safe|needs-review|no-changes", "destructiveOps": [] }
```

## Out of scope (by convention)

Auth/authz policy, cache/Redis strategy, S3 upload, background workers (Celery/ARQ),
CI/CD, security baseline (rate limiting, CSP), seed data. These are per-project
decisions — do not scaffold them here, and don't flag their absence as a gap.
