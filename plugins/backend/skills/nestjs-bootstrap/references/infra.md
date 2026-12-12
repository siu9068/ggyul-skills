# Phase 10 · Infra (§10.1–10.3)

Multi-stage Dockerfile, docker-compose, .dockerignore. Build context is the
**repo root** in both layouts (layout.md) — which in standalone mode is also the api
root. Paths below are the monorepo (`apps/api`) form; each section ends with its
standalone variant.

Every image tag is `node:<NODE_LTS>-alpine`, the LTS major resolved in phase 0 (substitute before writing). Node
stopped bundling corepack in 25, so each build stage installs it from npm before `corepack enable`;
a bare `RUN corepack enable` fails `corepack: not found` on these images (measured 2026-12-01 on
`node:26-alpine`).

## apps/api/docker/Dockerfile (monorepo)

```dockerfile
# Build from repo root: docker build -f apps/api/docker/Dockerfile .
# 'api' = apps/api package.json name — substitute your project name.
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable   # pins pnpm from root packageManager; Node 25+ images ship no corepack
WORKDIR /repo
# pnpm-workspace.yaml carries injectWorkspacePackages (needed by `pnpm deploy`) and the allowBuilds answers
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY apps/api/package.json apps/api/
COPY packages/contracts/package.json packages/contracts/
RUN pnpm install --frozen-lockfile --filter api...
COPY packages/contracts packages/contracts
COPY apps/api apps/api
RUN pnpm --filter api... build                  # contracts → api
# self-contained prod bundle (resolves workspace symlinks). Requires
# `injectWorkspacePackages: true` in pnpm-workspace.yaml (layout.md) — copied above.
# pnpm 11 ignores the `.npmrc` spelling; with it, this line fails ERR_PNPM_DEPLOY_NONINJECTED_WORKSPACE.
RUN pnpm --filter api deploy --prod /out

FROM node:<NODE_LTS>-alpine AS production
# server UTC; display tz is the client's job.
# NOTE: no inline `# comment` on ENV/USER lines — BuildKit parses the rest of an
# `ENV key=value` line as more key=value pairs and errors ("can't find = in #").
# Comments for these instructions go on their own line. (RUN lines take shell # comments fine.)
ENV TZ=UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
WORKDIR /app
COPY --from=build /out .
# non-root
USER node
# tracks the API_PORT default (9999) — the container listens on whatever API_PORT says,
# so change this literal together with that default
HEALTHCHECK --interval=30s --timeout=3s \
  CMD node -e "require('http').get('http://localhost:9999/ping',r=>process.exit(r.statusCode===200?0:1))"
CMD ["node", "dist/main.js"]
```

## apps/api/docker/Dockerfile.debug (monorepo — dev variant, docker-compose uses it)

Same install stage as prod, but **no `nest build`/`deploy`** — compose bind-mounts the
source and runs `start:dev` in watch mode with the 9229 debug port exposed.

```dockerfile
# Build from repo root: docker build -f apps/api/docker/Dockerfile.debug .
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable
WORKDIR /repo
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY apps/api/package.json apps/api/
COPY packages/contracts/package.json packages/contracts/
RUN pnpm install --frozen-lockfile --filter api...
COPY packages/contracts packages/contracts
COPY apps/api apps/api
# deps come from this image; skip pnpm 11's pre-run workspace re-install (see below)
ENV pnpm_config_verify_deps_before_run=false
EXPOSE 9229
CMD ["pnpm", "--filter", "api", "start:dev"]
```

**The `ENV` line is required in a workspace.** pnpm 11 defaults `verify-deps-before-run`
to `install`: before `pnpm --filter api start:dev` runs, it compares the workspace with
what the last install recorded. This image installed only `--filter api...` (root, api,
contracts), but compose bind-mounts the whole repo, so the moment a sibling project
exists (`apps/web` from `nextjs-bootstrap`, a new `packages/*`) pnpm reports *"The
workspace structure has changed since last install"* and runs a full `pnpm install`
inside the container. That install aborts with `ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY`
and the service exits. Forcing it through (`CI=true`, the error's own hint) is
worse: it would write Linux packages into the sibling's **bind-mounted host**
`node_modules`. Measured 2026-09-23 on pnpm 11.21.0 with `apps/api` + `apps/web`: both
dev containers exited this way; with the `ENV` both came up. The setting is read only
from the environment variable (`pnpm_config_verify_deps_before_run`), not
`npm_config_*`. Consequence: after a `package.json` change, rebuild the image
(`docker compose up --build`); the container no longer syncs dependencies on its own.

## docker/Dockerfile + Dockerfile.debug (standalone)

No workspace links, so **no `pnpm deploy` and no `injectWorkspacePackages`** — `pnpm deploy` needs a
workspace and errors without one. The standalone equivalent is `pnpm prune --prod`
after the build: one install, then strip devDependencies in place and copy the whole
`node_modules` (including `.pnpm`, or the symlinks dangle) into the runtime stage.

```dockerfile
# Build from repo root: docker build -f docker/Dockerfile .
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable
WORKDIR /app
# pnpm-workspace.yaml carries the allowBuilds answers — without it the install dies with ERR_PNPM_IGNORED_BUILDS (dependencies.md).
# The comment sits on its own line: Docker reads words after a COPY as more source paths.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm build
RUN pnpm prune --prod                  # devDeps out; node_modules stays linkable

FROM node:<NODE_LTS>-alpine AS production
# server UTC; display tz is the client's job.
# NOTE: no inline `# comment` on ENV/USER lines — see the monorepo Dockerfile above.
ENV TZ=UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
WORKDIR /app
# same path as the build stage — pnpm's node_modules is a symlink tree into .pnpm
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY --from=build /app/package.json ./
USER node
HEALTHCHECK --interval=30s --timeout=3s \
  CMD node -e "require('http').get('http://localhost:9999/ping',r=>process.exit(r.statusCode===200?0:1))"
CMD ["node", "dist/main.js"]
```

`docker/Dockerfile.debug` — same install stage, no `pnpm build`/`prune`:
```dockerfile
# Build from repo root: docker build -f docker/Dockerfile.debug .
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable
WORKDIR /app
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
EXPOSE 9229
CMD ["pnpm", "start:dev"]
```

## .dockerignore (repo root — required)

```
**/node_modules
**/dist
.git
.env
```
The `**/` matters in a monorepo: a bare `node_modules` or `dist` matches only at the context
root, so the host's `apps/api/node_modules` and `apps/api/dist` would ride along in every build.
Shrinks context and keeps secrets out of the image. It must sit at the **repo root**:
Docker reads the `.dockerignore` next to the build context (`.`), so a copy in a
subdirectory (e.g. `apps/api/`) is silently ignored.

## docker-compose.yml (repo root, §10.2 — monorepo)

```yaml
name: acme-shop                                     # the project slug; see below
services:
  app:
    build: { context: ., dockerfile: apps/api/docker/Dockerfile.debug }
    ports: ['${DEBUG_PORT:-9229}:9229', '${API_PORT:-9999}:${API_PORT:-9999}']
    env_file: [{ path: .env, required: false }]    # repo-root .env — the only one; optional, see below
    environment: { STAGE: docker, DB_HOST: db, DB_PORT: 5432 }   # inside the compose network the db is always db:5432; .env's DB_PORT is for host processes
    depends_on: { db: { condition: service_healthy } }
    volumes:
      - .:/repo
      - /repo/node_modules                          # protect container installs
      - /repo/apps/api/node_modules
    command: pnpm --filter api start:dev
  db:
    image: postgres:16                              # pinned — no latest
    environment:
      POSTGRES_USER: ${DB_USER:-postgres}           # same root .env the app reads
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
      POSTGRES_DB: ${DB_NAME:-app}
    healthcheck: { test: ['CMD-SHELL', 'pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB'], interval: 5s, timeout: 3s, retries: 10 }
    volumes: [db_data:/var/lib/postgresql/data]
    ports: ['${DB_PORT_HOST:-5432}:5432']
volumes: { db_data: }
```

**`${VAR}` here resolves from the repo-root `.env`, and that is the point.** Compose
reads `${...}` from the shell or from a `.env` sitting **next to the compose file** —
never from `env_file:`, which is injected into the container long after the yaml is
parsed. Because this convention's only env file *is* the root one (config-env.md),
both halves read the same value: the app connects with the credentials the db was
created with, and the published port matches what the app was told to listen on. That
was the reason to have a single root file in the first place.

Two rules keep it from turning into the failure mode it replaces:

- **Every `${VAR}` carries a `:-default`.** An unset name otherwise expands to an empty
  string — `ports: ['5432:5432']` becomes `':5432'` and `docker compose up` dies on a
  bare `WARN … variable is not set`. CI and fresh clones run without a `.env`; the
  defaults are what keep `docker compose config` quiet there.
- **`$$` for anything the container's shell must expand.** A single `$` in the
  healthcheck is eaten by compose at parse time, so `$$POSTGRES_USER` is what reaches
  `pg_isready`.
- **`env_file` is `required: false`.** The short form `env_file: [.env]` is not a
  warning when the file is missing, it is a hard error (`env file …/.env not found`),
  so the `:-default` rule above could never keep `docker compose config` clean on a
  fresh clone or in CI, and this reference's own gate would fail. The long form needs
  Docker Compose ≥ 2.24. A missing `.env` still fails loudly where it matters: the app's
  Joi schema rejects the absent `DB_*` at boot.

**`name:` pins the compose project.** Without it compose names the project after the
directory, so a `db_data` volume another project left under the same directory name is
silently reused: measured 2026-10-17, `migration:generate` reported no changes against a
foreign schema. Write the project slug (lowercase letters, digits, `-`) from the project
name the user gave; ask when there is none, and a non-interactive run takes the repo
directory's name and marks it `assumed`.

`API_PORT` is both the listen port (the app reads it from `env_file`) and the host
side of the mapping, so changing one number in `.env` moves both. Keep host `DB_PORT` equal to `DB_PORT_HOST`. Compose sets the internal port to 5432.

### Standalone

Same file, at the repo root (which is the api root here) and the same `.env`. Only the
build paths and mounts change:

```yaml
name: acme-shop                                     # the project slug, as above
services:
  app:
    build: { context: ., dockerfile: docker/Dockerfile.debug }
    ports: ['${DEBUG_PORT:-9229}:9229', '${API_PORT:-9999}:${API_PORT:-9999}']
    env_file: [{ path: .env, required: false }]
    environment: { STAGE: docker, DB_HOST: db, DB_PORT: 5432 }   # inside the compose network the db is always db:5432; .env's DB_PORT is for host processes
    depends_on: { db: { condition: service_healthy } }
    volumes:
      - .:/app
      - /app/node_modules                           # protect container installs
    command: pnpm start:dev
  db: # …unchanged from above
```

Add a `valkey`/redis service only in projects that actually adopt caching (per
guide 부록) — not by default.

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
- Keep a top-level `name:` that is there. If there is none, add the project slug. That moves
  the stack to new `<slug>_*` volumes; the old directory-named ones stay on disk, so say so in
  the report instead of deleting them.
- If a host port you want is already published by another service, pick the next free
  one and change it **in the root `.env`** (`API_PORT`, `DB_PORT_HOST`, …) rather than
  hardcoding it in the yaml — the `${VAR}:-default` mapping already routes both the
  binding and the value the app reads through that one file.
- If the existing compose file uses per-app `env_file:` entries, leave them; adding a
  root `.env` alongside them is what creates the drift this convention removes. Fold
  them into the root file in one deliberate pass instead, or not at all.

Gate: after the merge, `docker compose config` still lists the pre-existing services
alongside yours, and no host port is bound twice.

## Gate

`Dockerfile` (multi-stage, non-root, version-pinned base, HEALTHCHECK), root `.dockerignore`,
and root `docker-compose.yml` (top-level `name:`, pinned `postgres:16`, `depends_on` healthcheck) exist —
compose and `.dockerignore` sit at the **repo root with context `.` in both layouts**,
and `env_file:` names the repo-root `.env` (`required: false`) — never `apps/api/.env`.
No `latest` tags anywhere. Use `:-default` for every interpolated variable.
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

Layout-specific: **monorepo** — `pnpm --filter api deploy --prod /out` produces a
runnable bundle (`/out/dist/main.js` + `node_modules/@app/contracts`), which requires
`injectWorkspacePackages: true` in the `pnpm-workspace.yaml` the Dockerfile copies
(`pnpm config get injectWorkspacePackages` prints `true`), and `Dockerfile.debug` carries
`ENV pnpm_config_verify_deps_before_run=false`. **Standalone** — no `pnpm deploy`;
`pnpm prune --prod` leaves a `node_modules` the runtime stage can run `dist/main.js`
against.

Dev container, when the user has agreed to bind ports: `docker compose up -d --build app`,
then `docker compose ps` shows `app` running (not `exited`) and `GET /ping` answers on
`API_PORT`. `docker compose config` cannot see a dev image that dies at start.
