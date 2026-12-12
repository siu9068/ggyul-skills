# Phase 10 · Infra (Docker + compose)

Multi-stage Dockerfile, a dev variant, compose, `.dockerignore`. The build context and
the compose file are at the **repo root in both layouts** — in standalone mode the repo
root *is* `WEB_ROOT`; in monorepo mode it is one level above `apps/web`. Docker only
reads the `.dockerignore` sitting next to the context, so a copy inside `apps/web/` is
silently ignored.

Paths below are the monorepo (`apps/web`) form; each section ends with its standalone
variant.

Replace `<NODE_LTS>` in every image tag with the major resolved in phase 0.
Install corepack before invoking it on images that do not bundle it.

## `NEXT_PUBLIC_*` are build arguments, not runtime env

The one Next-specific trap, and the reason this Dockerfile does not look like the API
ones. `NEXT_PUBLIC_*` values are **inlined as string literals when `next build` runs**
(api-layer.md), so passing them at `docker run -e` time does nothing — the browser
bundle already has whatever was set at build. They must be `ARG`s consumed in the build
stage.

The consequence is structural: **one image cannot serve two tiers** with different public
values. Staging and prod are separate builds, not the same image with different env.
Server-only secrets are the opposite — never bake those in; they stay runtime env.

## apps/web/docker/Dockerfile (monorepo)

```dockerfile
# Build from repo root:
#   docker build -f apps/web/docker/Dockerfile \
#     --build-arg NEXT_PUBLIC_API_BASE_URL=https://api.example.com .
# 'web' = apps/web package.json name — substitute your project name.
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable
WORKDIR /repo
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY apps/web/package.json apps/web/
COPY packages/contracts/package.json packages/contracts/
RUN pnpm install --frozen-lockfile --filter web...
COPY packages/contracts packages/contracts
COPY apps/web apps/web
# inlined into the client bundle by `next build` — must be present HERE, not at runtime
# the defaults repeat the code's fallbacks: an ARG nobody passes becomes an empty ENV, `??` does not
# replace an empty string, and `new URL("")` in layout.tsx then fails the build
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:9999
ARG NEXT_PUBLIC_SITE_URL=http://localhost:3000
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL
ENV NEXT_PUBLIC_SITE_URL=$NEXT_PUBLIC_SITE_URL
RUN pnpm --filter web build

FROM node:<NODE_LTS>-alpine AS production
# server UTC; display tz is the client's job.
# NOTE: no inline `# comment` on ENV/USER lines — BuildKit parses the rest of an
# `ENV key=value` line as more key=value pairs and errors ("can't find = in #").
ENV TZ=UTC
ENV NODE_ENV=production
# standalone server.js binds to $HOSTNAME, which Docker sets to the container id, so localhost
# inside the container (the HEALTHCHECK) gets ECONNREFUSED and the container turns unhealthy
ENV HOSTNAME=0.0.0.0
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
WORKDIR /app
# `output: "standalone"` (build-config.md) emits a self-contained server + its
# node_modules. static/ and public/ are NOT included in it — copy both, or every
# asset 404s while the pages themselves render.
# `public/` must EXIST for this COPY to resolve, and `create-next-app --empty` does not create it
# (verified). This convention keeps assets in `src/assets/`, so it stays legitimately empty — make it
# `mkdir -p <WEB_ROOT>/public && touch <WEB_ROOT>/public/.gitkeep`. The `.gitkeep` is the load-bearing
# half: git does not track empty directories, so without it the build works here and breaks on a clone.
COPY --from=build /repo/apps/web/.next/standalone ./
COPY --from=build /repo/apps/web/.next/static ./apps/web/.next/static
COPY --from=build /repo/apps/web/public ./apps/web/public
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD node -e "require('http').get('http://localhost:3000/',r=>process.exit(r.statusCode<500?0:1))"
# standalone traces the monorepo layout into the output — server.js sits under apps/web
CMD ["node", "apps/web/server.js"]
```

> **The `server.js` path differs by layout.** In a workspace build, `output: "standalone"`
> reproduces the repo tree inside the output, so the entrypoint is
> `apps/web/server.js` — not `server.js`. Standalone mode has no such nesting.
> Getting this wrong fails at container start with `Cannot find module`, never at build.

## apps/web/docker/Dockerfile.debug (monorepo — dev variant, compose uses it)

Same install stage, no build: compose bind-mounts the source and runs `next dev`.

```dockerfile
# Build from repo root: docker build -f apps/web/docker/Dockerfile.debug .
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable
WORKDIR /repo
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY apps/web/package.json apps/web/
COPY packages/contracts/package.json packages/contracts/
RUN pnpm install --frozen-lockfile --filter web...
COPY packages/contracts packages/contracts
COPY apps/web apps/web
# deps come from this image; skip pnpm 11's pre-run workspace re-install (see below)
ENV pnpm_config_verify_deps_before_run=false
EXPOSE 3000
CMD ["pnpm", "--filter", "web", "dev"]
```

**The `ENV` line is required in a workspace.** pnpm 11 defaults `verify-deps-before-run`
to `install`: before `pnpm --filter web dev` runs, it compares the workspace with what
the last install recorded. This image installed only `--filter web...`, but compose
bind-mounts the whole repo, so any sibling project (`apps/api`, which is usually there
first) makes pnpm report *"The workspace structure has changed since last install"* and
run a full `pnpm install` in the container. That aborts with
`ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY` and the service exits; forcing it with
`CI=true` (the error's own hint) would write Linux packages into the sibling's
**bind-mounted host** `node_modules`. Measured 2026-09-23 on pnpm 11.21.0 with
`apps/api` + `apps/web`: both dev containers exited this way; with the `ENV` both came up.
Only the `pnpm_config_verify_deps_before_run` environment variable is read (not
`npm_config_*`). After a `package.json` change, rebuild: `docker compose up --build`.

## docker/Dockerfile + Dockerfile.debug (standalone)

No workspace, so the install stage is flat and `server.js` sits at the output root.

```dockerfile
# Build from repo root:
#   docker build -f docker/Dockerfile --build-arg NEXT_PUBLIC_API_BASE_URL=… .
FROM node:<NODE_LTS>-alpine AS build
RUN npm install -g corepack && corepack enable
WORKDIR /app
# pnpm-workspace.yaml carries the allowBuilds answers (sharp, unrs-resolver); without it the
# frozen install dies ERR_PNPM_IGNORED_BUILDS (measured 2026-09-23, pnpm 11.21.0)
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
# the defaults repeat the code's fallbacks: an ARG nobody passes becomes an empty ENV, `??` does not
# replace an empty string, and `new URL("")` in layout.tsx then fails the build
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:9999
ARG NEXT_PUBLIC_SITE_URL=http://localhost:3000
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL
ENV NEXT_PUBLIC_SITE_URL=$NEXT_PUBLIC_SITE_URL
RUN pnpm build

FROM node:<NODE_LTS>-alpine AS production
ENV TZ=UTC
ENV NODE_ENV=production
# standalone server.js binds to $HOSTNAME, which Docker sets to the container id, so localhost
# inside the container (the HEALTHCHECK) gets ECONNREFUSED and the container turns unhealthy
ENV HOSTNAME=0.0.0.0
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
WORKDIR /app
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
# public/ must exist here too — same `.gitkeep` prerequisite as the monorepo Dockerfile above
COPY --from=build /app/public ./public
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD node -e "require('http').get('http://localhost:3000/',r=>process.exit(r.statusCode<500?0:1))"
CMD ["node", "server.js"]
```

`docker/Dockerfile.debug` — same install stage (including the `pnpm-workspace.yaml` COPY), `CMD ["pnpm", "dev"]`.

## .dockerignore (repo root — required)

```
**/node_modules
**/.next
**/dist
.git
.env
!.env.example
```
A bare `node_modules` or `.next` matches only at the context root, so in a monorepo it lets
`apps/web/.next` and `apps/web/node_modules` through (measured 2026-12-01: 104 MB of context
with the bare names, 5 kB with `**/`). When the file already exists, add the missing lines
and widen its bare `node_modules`/`dist` to the `**/` form; drop nothing.

Shrinks the context and keeps secrets out of the image. `.next` matters more here than
in an API project — a local dev build is hundreds of megabytes that would be copied in
and then thrown away by the build stage.

## docker-compose.yml (repo root — monorepo)

```yaml
services:
  web:
    build:
      context: .
      dockerfile: apps/web/docker/Dockerfile.debug
    ports: ['${WEB_PORT:-3000}:${WEB_PORT:-3000}']
    env_file: [{ path: .env, required: false }]    # repo-root .env — the only one; optional, see below
    # PORT is set HERE, per service, never in the shared .env — see below
    environment: { PORT: '${WEB_PORT:-3000}' }
    volumes:
      - .:/repo
      - /repo/node_modules                          # protect container installs
      - /repo/apps/web/node_modules
      - /repo/apps/web/.next
    command: pnpm --filter web dev
```

> **`PORT` is why the shared file uses `WEB_PORT`.** Next reads a bare `PORT` and binds
> to it, so if `PORT` ever lands in the root `.env` — which the api bootstrap would do
> if it named its variable `PORT` instead of `API_PORT` — `env_file: [.env]` hands it
> to this container too and `next dev` comes up on the api's port. Both containers
> report healthy; `localhost:3000` just never answers, and nothing logs a conflict.
> The root file therefore carries `WEB_PORT`, and this `environment:` block translates
> it into the `PORT` Next wants, scoped to one service where it is harmless. The `dev`
> script also passes `-p` from `WEB_PORT` (build-config.md), and the flag beats `PORT`,
> so the container and a host `pnpm dev` bind the same port.

> **In the root `.env`, `NEXT_PUBLIC_API_BASE_URL` stays a *browser-reachable* URL, not
> the compose service name.** The fetch runs in the user's browser, outside the compose
> network, so `http://app:9999` resolves to nothing. Use `http://localhost:${API_PORT}`
> (the api's published port) even though a server-side call could have used the service
> name. Only wire the service name into a variable the *server* reads — which is also
> why `DB_HOST: db` is a per-service `environment:` override on the api rather than a
> value in the shared file.

There is **no `db` service here** — a frontend has none. In a monorepo where the API's
bootstrap already wrote compose, this `web` service is merged into that file (below) and
shares its network.

### Standalone

Same file, at the repo root (which is `WEB_ROOT` here) and the same `.env`. Only the
build paths and mounts change:

```yaml
services:
  web:
    build: { context: ., dockerfile: docker/Dockerfile.debug }
    ports: ['${WEB_PORT:-3000}:${WEB_PORT:-3000}']
    env_file: [{ path: .env, required: false }]
    environment: { PORT: '${WEB_PORT:-3000}' }
    volumes:
      - .:/app
      - /app/node_modules
      - /app/.next
    command: pnpm dev
```

`${VAR}` resolves from the repo-root `.env` and nowhere else: compose expands `${...}`
from the shell or a `.env` next to the compose file, never from `env_file:`, which is
injected into the container long after the yaml is parsed. Since the root `.env` *is*
the only env file (api-layer.md), that is the same file the app reads — which is the
whole point of having one.

**Every `${VAR}` needs its `:-default`.** An unset name expands to an empty string, so
`'3000:3000'` becomes `':3000'` and `docker compose up` dies on a bare
`WARN … variable is not set`. CI and fresh clones have no `.env`; the defaults are what
keep them quiet.

**`env_file` is `required: false` for the same reason.** The short form `env_file: [.env]`
is a hard error when the file is missing (`env file …/.env not found`), not a warning, so
no amount of `:-default` keeps `docker compose config` clean without it. The long form
needs Docker Compose ≥ 2.24.

`NEXT_PUBLIC_*` is deliberately **not** in this service's `environment:` block. Those
values are inlined at `next build` time, so setting them at run time does nothing for
the browser bundle — in dev they come from the root `.env` via `next.config.ts`
(build-config.md), and in a prod image they are build `ARG`s (top of this file).

## Merging into an existing root `docker-compose.yml`

The compose file is **shared repo infrastructure** — a sibling app's bootstrap may
already own it. If it exists, read it and add only what is missing; never rewrite it
wholesale.

- Add your app's service only if no service of that name is there. Leave every other
  service, its ports, env, and the file's existing formatting untouched.
- Preserve all existing services, networks and volumes. The web app needs no database service.
- If a host port you want is already published by another service, change it **in the
  root `.env`** (`WEB_PORT`, `API_PORT`, …) rather than hardcoding it in the yaml —
  the `${VAR}:-default` mapping already routes both the binding and the value the app
  reads through that one file.
- If the existing compose file uses per-app `env_file:` entries, leave them; adding a
  root `.env` alongside them is what creates the drift this convention removes. Fold
  them into the root file in one deliberate pass instead, or not at all.
- **Adding `apps/web` changes the workspace for every sibling dev container.** A sibling
  whose `Dockerfile.debug` installs with `--filter` and lacks
  `ENV pnpm_config_verify_deps_before_run=false` (an api scaffolded before this rule)
  starts failing at the next `docker compose up` with
  `ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY`, although nothing in its own files changed.
  That Dockerfile belongs to the other app, so do not edit it: grep for the setting and,
  when it is missing, report the one-line fix in the final report.

Gate: after the merge, `docker compose config` still lists the pre-existing services
alongside yours, and no host port is bound twice.

For this skill that is the common case, not the edge case: `apps/api` is usually
bootstrapped first, so the file already has `app`/`api` + `db`, and this phase adds
exactly one `web` block to it.

## Gate

- `output: "standalone"` is set in `next.config.ts` (build-config.md) — without it
  `.next/standalone` never exists and the runtime stage copies nothing.
- `Dockerfile` (multi-stage, non-root, version-pinned base, HEALTHCHECK),
  `Dockerfile.debug`, root `.dockerignore`, and root `docker-compose.yml` exist.
- Every `NEXT_PUBLIC_*` the app reads is an `ARG` in the build stage.
- `env_file:` names the repo-root `.env` with `required: false`; no `apps/web/.env*` exists.
- Monorepo: the Dockerfiles `COPY` no `.npmrc`, and `Dockerfile.debug` carries
  `ENV pnpm_config_verify_deps_before_run=false`.
- No bare `PORT` anywhere in the root `.env` — only `WEB_PORT`, translated per service.
- No `latest` tags. Verify defaults without moving or editing the user's `.env`.
  From the repo root, check for exit 0 and no unset-variable warnings. A setup
  that needs external includes cannot be verified by this isolated copy alone.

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
- `docker compose config` lists any pre-existing services alongside `web`, and binds no
  host port twice.
- The prod image starts and serves `/` — check the `server.js` path matches the layout
  (`apps/web/server.js` in a workspace build, `server.js` standalone).

Run Compose only with host-port approval. If project-setup owns the combined smoke
test, leave that run to it. Otherwise record `docker compose ps -a` first, reuse a
running web service, and start only a missing web service with
`docker compose up -d --build --no-deps --no-recreate web`. Leave stopped pre-existing
containers alone unless the user approves restarting them. Wait for HTTP readiness on
`WEB_PORT` at `/` and, with the auth seed, `/login`. A one-shot axum `migrate`
service finishing with `Exited (0)` is expected. Check failures with logs and clean
up only containers created for this test, preserving existing services and volumes.
