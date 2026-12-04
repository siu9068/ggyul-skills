# Phase 2 · Dependencies

Minimal runtime bundle plus a dev group.

## Version policy: newest that the stack accepts

No package below carries a version. `uv add` resolves the newest set that works together
on `PY` (phase 0), writes each floor into `pyproject.toml` itself (`"fastapi>=0.165.0"`)
and the exact pins into `uv.lock`, which is what the container installs. A floor written
here by hand goes stale without anyone noticing.

uv's resolver refuses a set that conflicts, so there is no separate compatibility check
for the packages. The interpreter is the part that can be too new: in the weeks after a
Python release, a package with compiled code (`asyncpg`, `uvloop`, `httptools`,
`greenlet`, `pydantic-core`) may not have a wheel for it yet, and uv then tries to compile
it, which fails in the slim Docker image. The gate checks that with `--no-build`. When it
names a package, step `PY` down one minor in the five places phase 0 lists, run
`uv python pin <that minor>` and `uv lock` again, and say so in the report.

The references were measured on FastAPI 0.1xx, SQLAlchemy 2.x and Pydantic 2. On a newer
major of one of these, say so in the report and let the gates decide. If the code in the
references no longer runs against it, hold that package below the new major
(`uv add "sqlalchemy[asyncio]<3"`) and report both the error and the ceiling.

Resolved on 2026-12-01 with Python 3.15.2: fastapi 0.165.0, uvicorn 0.55.0, sqlalchemy
2.1.9, asyncpg 0.32.0, alembic 1.20.1, pydantic 2.14.4, pydantic-settings 2.16.3, structlog
26.1.0, pytest 9.2.0, pytest-asyncio 1.5.0, httpx 0.29.0, asgi-lifespan
2.1.0, mypy 2.4.1, ruff 0.17.6.

## Runtime

```bash
uv add fastapi "uvicorn[standard]" "sqlalchemy[asyncio]" asyncpg alembic pydantic pydantic-settings structlog
```

| Package | Why it is in the minimal set |
|---|---|
| `fastapi` | the framework |
| `uvicorn[standard]` | the ASGI server; `[standard]` adds uvloop and httptools, which is most of the throughput |
| `sqlalchemy[asyncio]` | **the extra is not optional** — see below |
| `asyncpg` | the async PostgreSQL driver; `psycopg2` cannot back an async engine |
| `alembic` | migrations (phase 5) |
| `pydantic-settings` | fail-fast env validation (phase 4) |
| `structlog` | structured logging (phase 7) |

Deliberately **not** here: `orjson`. FastAPI 0.165 deprecates `ORJSONResponse` (every first
request logged `FastAPIDeprecationWarning: ORJSONResponse is deprecated, FastAPI now
serializes data directly to JSON bytes via Pydantic`, measured 2026-12-01), so the app uses
the default response class and the handlers return `JSONResponse`.

Also not here: `fastapi[standard]`. That extra pulls `fastapi-cli`,
`jinja2`, and `python-multipart` into the production image for a service that
renders no templates and accepts no file uploads. Add `python-multipart` the day a
route actually takes a form.

## Dev group

```bash
uv add --dev pytest pytest-asyncio httpx asgi-lifespan mypy ruff
```

`ruff` replaces both the linter and the formatter, so there is no separate
black/isort/flake8 to keep in sync. `asgi-lifespan` is only needed for tests that
must exercise startup/shutdown (phase 11).

## Then

```bash
uv sync
```

## The two failures worth knowing before they happen

**`sqlalchemy` without `[asyncio]`.** The extra is what pulls in `greenlet`, the
library SQLAlchemy uses to bridge its synchronous internals into async code. Install
bare `sqlalchemy` and everything imports fine, `create_async_engine` returns fine,
and then the *first query at runtime* raises `MissingGreenlet`. Because it fails at
query time rather than import time, it survives every static check and shows up as a
500 on the first real request. If a platform ever ships a wheel-less `greenlet`, add
it explicitly rather than dropping the extra.

**A `postgresql://` URL.** SQLAlchemy picks the driver from the URL scheme, and
`postgresql://` means psycopg2. Handing that to `create_async_engine` raises
`InvalidRequestError: The asyncio extension requires an async driver`. The URL must
be `postgresql+asyncpg://` — phase 4 builds it that way, so the trap only appears
when someone pastes a connection string from a dashboard.

A related asyncpg difference: it does **not** accept libpq query parameters like
`?sslmode=require`. TLS is configured through `connect_args={"ssl": ...}` on the
engine, so strip any `sslmode` a managed-database provider hands you rather than
appending it to the URL.

## Gate

`uv sync --no-build --no-install-project` exits 0: it installs wheels only (the project
itself is left out, since it has no wheel), so a pass means every dependency ships a wheel
for `PY` on this machine. The Docker build in phase 10 is the same check for Linux. That
command takes the project out of the venv, so run plain `uv sync` after it: it exits 0 and
`uv.lock` exists. *Fallback:* on a resolution failure, report
the resolver output verbatim and stop — every later phase imports these packages, so
a partial install turns one clear error into a cascade of import errors.

## Idempotency

If `uv.lock` already exists, run `uv sync` and add only the missing packages. Do not
regenerate the lockfile from scratch — that silently upgrades transitive pins the
project may already have been tested against.
