# Phase 10: Infra

Multi-stage Dockerfile with cargo-chef, docker-compose, `.dockerignore`. The build
context is the **repo root** in both layouts; compose and `.dockerignore` sit there too.
There is no `Dockerfile.debug` and no bind mount: `cargo run -p api` on the host is the dev loop,
and the compose `app` service runs the release image.

## docker/Dockerfile (standalone)

```dockerfile
# Build from the repo root: docker build -f docker/Dockerfile .
# cargo-chef splits the build so dependencies are a cached layer: editing src/ rebuilds only our crates.
FROM lukemathwalker/cargo-chef:<CHEF_TAG> AS chef
WORKDIR /app

FROM chef AS planner
COPY . .
RUN cargo chef prepare --recipe-path recipe.json

FROM chef AS build
COPY --from=planner /app/recipe.json recipe.json
RUN cargo chef cook --release --locked --recipe-path recipe.json
COPY . .
# default-members = [".", "migration"], so this builds both the api and the migration binary
RUN cargo build --release --locked

FROM debian:13.8-slim AS production
# curl is only for the HEALTHCHECK below
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app/target/release/api /app/api
COPY --from=build /app/target/release/migration /app/migration
# server clock is UTC; display time zones are the client's job
ENV TZ=UTC
USER app
# shell form, so API_PORT is read from the container env at check time (9999 = the config default)
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -fsS "http://localhost:${API_PORT:-9999}/ping" || exit 1
CMD ["/app/api"]
```

## apps/api/docker/Dockerfile (monorepo)

Same file; three lines change. The context is still the repo root, so the api is copied
from `apps/api`, and `--bin` stops the release build from also compiling
`export-openapi`.

```dockerfile
# Build from the repo root: docker build -f apps/api/docker/Dockerfile .
# cargo-chef splits the build so dependencies are a cached layer: editing src/ rebuilds only our crates.
FROM lukemathwalker/cargo-chef:<CHEF_TAG> AS chef
WORKDIR /app

FROM chef AS planner
COPY apps/api .
RUN cargo chef prepare --recipe-path recipe.json

FROM chef AS build
COPY --from=planner /app/recipe.json recipe.json
RUN cargo chef cook --release --locked --recipe-path recipe.json
COPY apps/api .
RUN cargo build --release --locked --bin api --bin migration

FROM debian:13.8-slim AS production
# curl is only for the HEALTHCHECK below
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app/target/release/api /app/api
COPY --from=build /app/target/release/migration /app/migration
# server clock is UTC; display time zones are the client's job
ENV TZ=UTC
USER app
# shell form, so API_PORT is read from the container env at check time (9999 = the config default)
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -fsS "http://localhost:${API_PORT:-9999}/ping" || exit 1
CMD ["/app/api"]
```

### Why these lines

- **G12: pinned images.** The builder is the cargo-chef image pinned to a published tag for
  `RUST_STABLE`'s minor (phase 0), and the runtime is the newest `debian:13.x-slim` point
  release (same Debian, trixie, so the glibc matches). No `latest`. Resolve both tags instead
  of copying the ones above. The runtime:
  ```bash
  curl -fs "https://hub.docker.com/v2/repositories/library/debian/tags?name=13.&page_size=100" \
    | grep -oE '"name":"13\.[0-9]+-slim"' | cut -d'"' -f4 | sort -V | tail -1
  ```
  That printed `13.8-slim` on 2026-12-01; a tag copied from here stays six point releases of
  security fixes behind. The builder: cargo-chef publishes a patch release some days after
  Rust does, so take the newest tag inside the minor:
  ```bash
  curl -fs "https://hub.docker.com/v2/repositories/lukemathwalker/cargo-chef/tags?name=rust-${RUST_STABLE%.*}.&page_size=100" \
    | grep -oE '"name":"[0-9.]+-rust-[0-9.]+-slim-trixie"' | cut -d'"' -f4 | sort -V | tail -1
  ```
  On 2026-12-01 that printed `0.1.78-rust-1.100.0-slim-trixie` for Rust 1.100.1. The rustc in
  the image has to be at or above `rust-version`, which a tag inside the same minor is. If
  the minor has no tag yet, report the unavailable builder. Keep the selected Rust version.
- **G6: HEALTHCHECK in shell form.** A hardcoded `9999` failed the check when the
  container ran with `API_PORT=9998`. `${API_PORT:-9999}` is expanded by the shell at
  check time, from the container's environment.
- `--locked`: the build fails instead of re-resolving when `Cargo.lock` is stale.
- Non-root `app` user, uid 10001 (measured `uid=10001(app)` in the container).
- Both binaries ship. Migrations run as a separate step, never at app boot: compose's
  one-shot `migrate` service runs `/app/migration up` before `app` starts (below), and
  `docker compose run --rm app /app/migration status` (also `up`, `down`) runs it by hand.

Measured (standalone, 2026-11-30): cold `--no-cache` build 1m20s, a `src/`-only change
11.9 s, a `Cargo.toml` change about 60 s, image 219 MB. Monorepo compose build 50.8 s,
healthy.

## .dockerignore (repo root)

Standalone:
```gitignore
target
.git
.env
*.rs.bak
# the builder image pins its own Rust; with this file rustup would download `stable` at build time
rust-toolchain.toml
```

Monorepo (the `target/` is under `apps/api`, and a web app brings `node_modules`):
```
**/target
**/node_modules
.git
.env
*.rs.bak
# the builder image pins its own Rust; with this file rustup would download `stable` at build time
**/rust-toolchain.toml
```

Docker reads only the `.dockerignore` next to the context, so a copy under `apps/api`
would be ignored. Without the `target` line the context upload is gigabytes (a debug
`target/` reached 2.5 GB in the golden project) and the planner's `COPY` invalidates on
every local build.

`rust-toolchain.toml` stays out of the context. The cargo-chef image has a single
toolchain, `1.100.0-aarch64-unknown-linux-gnu` on the arm64 host that measured it, and no
`stable`. With the file copied in, the planner's first `cargo` call printed
`syncing channel updates for stable-aarch64-unknown-linux-gnu`, downloaded 5 components
and warned `the missing active toolchain ... has been auto-installed` (2026-11-30). The
image would then build with whatever stable is current that day instead of the pinned Rust
(G12). With the line, the planner logged no rustup activity, a `--no-cache` compose build
took 47.6 s and the app reached `healthy`. The monorepo pattern `**/rust-toolchain.toml`
was checked with a throwaway build: `COPY apps/api /app` left only `Cargo.toml` in `/app`.

## docker-compose.yml (repo root)

Standalone:
```yaml
name: acme-shop
services:
  app:
    build: { context: ., dockerfile: docker/Dockerfile }
    ports: ['${API_PORT:-9999}:${API_PORT:-9999}']
    env_file: [{ path: .env, required: false }]
    # inside the compose network the db is always db:5432; .env's DB_PORT is for host processes
    environment: { STAGE: docker, DB_HOST: db, DB_PORT: 5432 }
    # the app never migrates at boot: the one-shot migrate service below runs first
    depends_on: { migrate: { condition: service_completed_successfully } }
  migrate:
    build: { context: ., dockerfile: docker/Dockerfile }
    command: ['/app/migration', 'up']
    env_file: [{ path: .env, required: false }]
    environment: { DB_HOST: db, DB_PORT: 5432 }
    depends_on: { db: { condition: service_healthy } }
    restart: 'no'
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
      POSTGRES_DB: ${DB_NAME:-app}
    healthcheck: { test: ['CMD-SHELL', 'pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB'], interval: 5s, timeout: 3s, retries: 10 }
    volumes: [db_data:/var/lib/postgresql/data]
    ports: ['${DB_PORT_HOST:-5432}:5432']
volumes: { db_data: }
```

Monorepo: identical except the two build lines (`app` and `migrate`):
```yaml
    build: { context: ., dockerfile: apps/api/docker/Dockerfile }
```

- **`migrate` runs every pending migration before `app` starts**, so `docker compose up`
  alone brings a fresh clone, or a pull that added a migration, to a working schema. It is
  the same image as `app` running the other binary, exits when done (`restart: 'no'`), and
  `app` waits for `service_completed_successfully`: a failing migration keeps `app` down
  instead of serving against a half-migrated schema. With nothing pending it prints
  `No pending migrations` and exits 0, which includes phase 10, before any domain exists
  (measured 2026-12-11 with an empty `Migrator` and with `create_user`, on a fresh volume
  and again on a migrated one). A new migration ships with `docker compose up -d --build`;
  the rebuilt `migrate` applies it. Destructive migrations are still reviewed by
  `axum-migration` before they are committed: this service applies whatever is registered.

- **`name:`** is the project slug (lowercase letters, digits, `-`) from the project name
  the user gave. It names the compose project only; the crate stays `api` and `DB_NAME`
  stays `app`. The golden files used `axum-golden` / `axum-golden-mono`; `acme-shop`
  above is a placeholder. A non-interactive run takes the repo directory's name, lowercased with every
  character outside `a-z0-9-` replaced by `-` (`e4.Pkxj` becomes `e4-pkxj`), and marks it `assumed`. Without `name:`, compose names the project after the directory and can
  silently reuse a foreign `db_data` volume left under the same name.
- **`${VAR}` resolves from the repo-root `.env`** (compose reads a `.env` next to itself),
  the same file the app reads, so the app connects with the credentials the db was
  created with. Every `${VAR}` has a `:-default` so `docker compose config` works on a
  fresh clone with no `.env`, and `env_file` is `required: false` for the same reason
  (needs Docker Compose ≥ 2.24). A missing `.env` still fails loudly where it matters: the
  app's `Settings` rejects the absent `DB_*` at boot.
- `$$POSTGRES_USER`: a single `$` is eaten by compose at parse time.
- `API_PORT` is both the listen port (the app reads it) and the host side of the mapping.
  `DB_PORT_HOST` is the published db port; `DB_PORT` is what host processes dial. Inside the
  network the app service overrides `DB_HOST: db, DB_PORT: 5432`.

## Merging into an existing root `docker-compose.yml`

The compose file is shared repo infrastructure; a sibling bootstrap (a web app, another
api) may already own it. If it exists, read it and add only what is missing. Never
rewrite it wholesale.

- Add the api service only if no service of that name exists. If `app` is already taken
  by a different stack, name this one `api` and use that name in every
  `docker compose run --rm <service> /app/migration ...` line you report; leave the
  existing service alone. The same goes for `migrate`: if that name is taken, call it
  `api-migrate` and point the api service's `depends_on` at it.
- **Reuse an existing `db`** instead of adding a second postgres: point the api's
  `DB_HOST` at it and keep its image and volume as they are, even when the volume is named
  differently from the block above. Write a `db` service only when none exists.
- Merge into the top-level `volumes:` map; do not replace it.
- Keep a top-level `name:` that is there. If there is none, add the project slug. That
  moves the stack to new `<slug>_*` volumes; the old directory-named ones stay on disk, so
  say so in the report instead of deleting them.
- If a host port you want is already published by another service, pick the next free
  one and change it in the root `.env` (`API_PORT`, `DB_PORT_HOST`, and `DB_PORT` with it),
  not in the yaml.
- If the existing file uses per-app `env_file:` entries, leave them. Folding them into the
  root `.env` is a separate, deliberate change.

## Create the repo-root `.env` before the first DB step

Phase 4 wrote only `.env.example`. From here on, everything that reaches the database
reads `.env`: this phase's container check, phase 11's tests, phase 12's migration and
phase 13. So before this phase's gate, from the repo root:

```bash
[ -f .env ] || cp .env.example .env
```

One `.env` in both layouts, never `apps/api/.env`. Do this even when the rest of the phase
is `skipped`. If 5432 or 9999 is taken on the host, edit `DB_PORT` + `DB_PORT_HOST` (keep
them equal) or `API_PORT` in that `.env`. The golden run used 5499 and 9998 because 9999
was taken by another process on the measuring machine; the defaults stay 5432 / 9999.

## Gate

- `Dockerfile` is multi-stage with pinned images (no `latest`), a non-root user and the
  shell-form HEALTHCHECK; repo-root `.dockerignore` and `docker-compose.yml` (top-level
  `name:`, `postgres:16`, `migrate` waiting on `service_healthy` and `app` waiting on
  `migrate` with `service_completed_successfully`) exist.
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

- Pre-existing compose services survive the merge and no host port is bound twice.
- When the user agreed to run docker: `docker compose up -d --build app`, then
  `docker compose ps -a` shows `migrate` exited `(0)` and `app` `healthy` (the first cold
  build takes 1 to 2 minutes; `created` meanwhile is not a failure),
  `curl -s localhost:${API_PORT:-9999}/ping` answers `pong`, and
  `docker compose run --rm app /app/migration status` runs.
  `docker compose config` cannot see an image that dies at start.
