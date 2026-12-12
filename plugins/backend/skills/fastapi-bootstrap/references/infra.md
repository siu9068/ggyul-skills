# Phase 10 · Infra (Docker + compose)

## Dockerfile (at the api root)

```dockerfile
# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:python<PY>-trixie-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first, WITHOUT the project. This layer is cached until uv.lock or
# pyproject.toml changes, so editing application code rebuilds in seconds instead of
# reinstalling every wheel. Installing the project in the same step would invalidate
# the cache on every source edit — the single biggest CI time sink in Python images.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-dev

COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev


FROM python:<PY>-slim-trixie AS runtime

RUN groupadd --system app && useradd --system --gid app --home-dir /app app

WORKDIR /app
COPY --from=builder --chown=app:app /app /app

# The venv's bin directory, not a `uv run` wrapper: uv is not installed in the
# runtime stage, which is the point — the final image ships the app and nothing else.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER app
EXPOSE 9999
# shell form so ${API_PORT} expands at container start — the exec form would pass
# the literal string to uvicorn. Default keeps the image runnable without an env.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${API_PORT:-9999}"]
```

**The two stages must agree on the Python minor version and on the Debian release.** Both
take `PY` from phase 0: `uv:python<PY>-trixie-slim` in the builder and
`python:<PY>-slim-trixie` in the runtime. The virtualenv copied between them contains
compiled artifacts and hardcoded interpreter paths, so a 3.15 venv on a 3.14 runtime fails
at import with a `ModuleNotFoundError` for a package that is visibly present on disk, and
wheels built against one glibc can fail to load on an older one. Change one, change both.

Check that both tags exist before writing them: `docker manifest inspect <image:tag>`. If a tag
is missing, report it. Obtain approval before selecting a different minor for both stages.

`UV_COMPILE_BYTECODE=1` pays a few seconds at build time to precompile `.pyc` files,
which removes the compile-on-first-import stall from the container's cold start —
worth it wherever an autoscaler creates pods under load. `UV_LINK_MODE=copy` avoids
hardlink warnings when the cache mount and the target are on different filesystems.

`--locked` (not `--frozen`) makes the build fail if `uv.lock` is out of date with
`pyproject.toml`, rather than quietly installing a stale dependency set.

## docker-compose.yml (repo root)

```yaml
services:
  db:
    image: postgres:16.6-alpine
    environment:                             # same root .env the api reads
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
      POSTGRES_DB: ${DB_NAME:-app}
    ports:
      - "${DB_PORT_HOST:-5432}:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER"]
      interval: 5s
      timeout: 3s
      retries: 10

  api:
    build:
      context: .
      dockerfile: Dockerfile
    env_file:              # repo-root .env, the only one (settings.md)
      - path: .env
        required: false    # the short form is a hard error when .env is absent (fresh clone, CI)
    environment:
      STAGE: docker
      DB_HOST: db          # overrides the .env value, which points at localhost
      DB_PORT: "5432"      # postgres listens on 5432 inside the network whatever DB_PORT_HOST publishes
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "${API_PORT:-9999}:${API_PORT:-9999}"

volumes:
  pgdata:
```

The yaml above is the **standalone** layout, where the repo root *is* the api root:
compose sits next to the `Dockerfile`.

**Monorepo (`apps/api`):** the compose file still goes at the **repo root**, not in
`apps/api` — one `docker compose up` per repo, one postgres, one network, so
`apps/web` and any sibling app share the db instead of each starting a private one.
Only the two path fields change:

```yaml
  api:
    build:
      context: apps/api        # still the api dir, not the root — see below
      dockerfile: Dockerfile
    # unchanged: still the repo-root .env, which is where compose already sits
```

**`env_file:` does not change with the layout** — it is `.env` at the repo root in both
(settings.md). The build context moves, the env file does not.

## `${VAR}` resolves from that same root `.env`

Compose reads `${...}` from the shell or from a `.env` sitting **next to the compose
file** — never from `env_file:`, which is injected into the container long after the
yaml is parsed. Because the root `.env` is the only env file, both halves agree: the
api connects with the credentials the db was created with, and the published port
matches what uvicorn was told to bind. That is the payoff of the single file.

Two rules keep it safe:

- **Every `${VAR}` carries a `:-default`.** An unset name expands to an empty string,
  so `"5432:5432"` becomes `":5432"` and `docker compose up` dies on a bare
  `WARN … variable is not set`. CI and fresh clones have no `.env`; the defaults are
  what keep them quiet.
- **`$$` for what the container's shell must expand.** A single `$` is consumed by
  compose at parse time, so the healthcheck needs `$$POSTGRES_USER`.

File location and **build context** are separate decisions. The context stays the api
dir either way, unlike the NestJS convention: a pnpm workspace has to build from the
root to resolve workspace links, but a uv project is self-contained, so a root context
would only copy the frontend into the backend image.

`condition: service_healthy` rather than a bare `depends_on`. Postgres accepts TCP
connections a second or two before it accepts queries, so a plain dependency starts
the api into a connection error on roughly every cold `compose up`.

Pin the image tags. `postgres:latest` means a major-version upgrade arrives on
whichever machine pulls next, and Postgres major upgrades do not read the old data
directory.

## .dockerignore

```
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
.git/
.env
tests/
```

`.venv/` first: a local virtualenv is hundreds of megabytes and would be copied into
the build context on every build, then thrown away. `.env` is excluded so real
secrets cannot end up in an image layer — compose injects it at runtime instead.

It goes **next to the build context**, which here is the api dir: `apps/api/.dockerignore`
in monorepo mode, the repo root standalone. Docker only reads the one beside the
context, so a copy at the repo root of a monorepo is silently ignored — and since the
root is where `.env` now lives, that copy would be the one that looks like it is doing
the work.

## Merging into an existing root `docker-compose.yml`

The compose file is **shared repo infrastructure** — a sibling app's bootstrap may
already own it. If it exists, read it and add only what is missing; never rewrite it
wholesale.

- Add your app's service only if no service of that name is there. Leave every other
  service, its ports, env, and the file's existing formatting untouched.
- **Reuse the existing `db`** rather than adding a second postgres — point your app's
  `DB_HOST` at it and keep its image and volume as-is, even when the volume is named
  differently from what this reference shows. Only write a `db` service when none exists.
- Merge into the top-level `volumes:` map; don't replace it.
- If a host port you want is already published by another service, change it **in the
  root `.env`** (`API_PORT`, `DB_PORT_HOST`, …) rather than hardcoding it in the yaml —
  the `${VAR}:-default` mapping already routes both the binding and the value the app
  reads through that one file.
- If the existing compose file uses per-app `env_file:` entries, leave them; adding a
  root `.env` alongside them is what creates the drift this convention removes. Fold
  them into the root file in one deliberate pass instead, or not at all.

Gate: after the merge, `docker compose config` still lists the pre-existing services
alongside yours, and no host port is bound twice.

## Gate

- Both stages name the same Python minor version.
- Every image tag is pinned; no `latest`.
- The runtime stage runs as a non-root user.
- `docker compose build` succeeds and the resulting image starts.
- `docker-compose.yml` is at the **repo root** — in monorepo mode that is one level
  above `apps/api`, with `context: apps/api` — and its `env_file:` is the repo-root
  `.env` in both layouts. No `apps/api/.env*` exists.
- `env_file:` uses the long form with `required: false`. The short form
  `env_file: .env` fails `docker compose config` outright (`env file …/.env not found`)
  whenever the file is missing, so no `:-default` can keep a fresh clone or CI clean.
  The long form needs Docker Compose ≥ 2.24.
- Use `:-default` for every interpolated variable.

Check interpolation defaults from the repo root without changing `.env` or inheriting application variables.
Require exit 0 and no unset-variable warnings. For external includes or required relative files,
report the limitation of the isolated check. Verify the real merged services separately.

```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  cp docker-compose.yml "$tmp/"
  cd "$tmp"
  env -i PATH="$PATH" HOME="$HOME" docker compose config >/dev/null
)
```

Only run `docker compose up` if the user has agreed — it binds host ports and creates
a named volume.
