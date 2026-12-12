# Phase 1: Layout

Two layouts, decided in phase 0:

- **standalone**: the repo root is the api. One Cargo workspace at the root with two
  crates, `api` (the server, at `.`) and `migration` (at `./migration`).
- **monorepo**: the same Cargo workspace moved to `apps/api`, inside a pnpm workspace
  that also holds `packages/contracts` (TypeScript types generated from OpenAPI) and,
  later, `apps/web`.

**Every other `references/*.md` is relative to the api root**: `apps/api` in monorepo
mode, the repo root standalone. Repo-root files are called out by name (`.env`,
`.env.example`, `.gitignore`, `.dockerignore`, `docker-compose.yml`, and in monorepo
mode `package.json` / `pnpm-workspace.yaml`). They sit at the repo root in both layouts.

Rust dependencies are managed by Cargo only. `apps/api` has no `package.json` and is
never a pnpm workspace member: the `apps/*` glob skips it because pnpm only counts a
directory with a `package.json`.

## Tree (api root)

```
<api root>/
├── Cargo.toml                 # phase 1 header, phase 2 dependencies
├── Cargo.lock                 # committed (this is a binary)
├── rust-toolchain.toml        # phase 1, stable + rustfmt + clippy
├── docker/Dockerfile          # phase 10
├── migration/
│   ├── Cargo.toml             # phase 1 header, phase 2 dependencies
│   └── src/
│       ├── lib.rs             # phase 5, empty Migrator
│       └── main.rs            # phase 5, the migration CLI
├── src/
│   ├── main.rs                # phase 6
│   ├── lib.rs                 # phase 6, build_app()
│   ├── state.rs               # phase 6
│   ├── router_groups.rs       # phase 6, the one registration site
│   ├── config.rs              # phase 4
│   ├── stage.rs               # phase 4
│   ├── db.rs                  # phase 5
│   ├── error.rs               # phase 7
│   ├── telemetry.rs           # phase 7
│   ├── health.rs              # phase 7
│   ├── openapi.rs             # phase 8
│   ├── bin/export-openapi.rs  # phase 8, monorepo only
│   ├── common/{mod,pagination,extract}.rs   # phase 9
│   └── domains/
│       ├── mod.rs             # phase 6, empty; one `pub mod <d>;` per domain
│       └── <d>/{mod,entity,repository}.rs + {admin,client}{,_service,_dto}.rs   # phase 12, axum-domain-module (+ types.rs for enums, service.rs for shared logic)
└── tests/
    ├── common/mod.rs          # phase 11
    └── http.rs                # phase 11
```

A domain is DDD-lite: `entity.rs` (SeaORM model), `repository.rs` (a concrete struct
whose functions take the pool or a transaction, no trait), then one set per interface:
`client.rs` and `admin.rs` (the two route sets), `client_service.rs` and `admin_service.rs`
(rules and error mapping), `client_dto.rs` and `admin_dto.rs` (request/response types with
`ToSchema`). An optional `service.rs` holds non-trivial logic both services share, and
`types.rs` exists when a field is an enum (a string-backed enum shared by the entity and
the DTOs). No repository trait and no mocks: tests run against a real Postgres
(testing.md). This skill writes none of those files. Phase 12 delegates them.

## Cargo.toml header (api root)

Write the header now; phase 2 appends `[dependencies]` and `[dev-dependencies]` with
`cargo add`. Why each line is there: build-config.md.

```toml
[workspace]
members = [".", "migration"]
# plain `cargo build|test|clippy` at the root covers both crates (otherwise only `api`)
default-members = [".", "migration"]

[package]
name = "api"
version = "0.1.0"
edition = "2024"
rust-version = "<RUST_MAJOR_MINOR>"   # RUST_STABLE's minor from phase 0, the newest stable Rust
publish = false
```

## migration/Cargo.toml header

```toml
[package]
name = "migration"
version = "0.1.0"
edition = "2024"
rust-version = "<RUST_MAJOR_MINOR>"   # RUST_STABLE's minor from phase 0, the newest stable Rust
publish = false

[lib]
name = "migration"
path = "src/lib.rs"
```

## rust-toolchain.toml (api root)

```toml
# rustup picks this toolchain for every cargo call under this directory, and installs it if missing.
# The floor is `rust-version` in Cargo.toml: the newest stable Rust on the day the project was scaffolded.
[toolchain]
channel = "stable"
components = ["rustfmt", "clippy"]
profile = "minimal"
```

rustup reads it for every `cargo` call under the api root, so every machine builds with
its `stable` toolchain and has rustfmt and clippy (rustup installs a missing channel or
component on first use). `stable` moves; the floor does not: `rust-version` in both
manifests makes an older rustc stop with
`rustc 1.93.1 is not supported by the following packages:` before compiling anything
(measured on 1.93.1 against a 1.94 floor). The floor is the newest stable Rust at scaffold
time, so cargo's resolver locks the newest crates instead of ones an older compiler could
still build (`Locking … to latest Rust 1.100 compatible versions`). The tree itself builds
from 1.94 up: verified 2026-11-30 on 1.94.1 and 1.100.1 (build, clippy, tests). The
Docker build ignores this file (`.dockerignore`, infra.md) and uses the image's own Rust.

## Placeholders so phase 2 can build

Cargo refuses a workspace whose members have no target. Write two throwaway files;
phases 5 and 6 overwrite both:

- `src/main.rs`: `fn main() {}`
- `migration/src/lib.rs`: empty file

Do not run `cargo new` / `cargo init` here. Inside an existing workspace `cargo new`
edits `members` on its own, and both write files this skill then has to undo.

---

# Monorepo mode: repo-root files

`pnpm-workspace.yaml`
```yaml
# apps/api is a Cargo workspace with no package.json, so pnpm never treats it as a member.
packages:
  - 'apps/*'
  - 'packages/*'
```

`package.json` (repo root). `packageManager` is the host's `pnpm -v`; the golden
project ran pnpm 11.1.1. `codegen:api` is explained in openapi.md.
```json
{
  "name": "monorepo-root",
  "private": true,
  "packageManager": "pnpm@11.1.1",
  "scripts": {
    "codegen:api": "cargo run -q --manifest-path apps/api/Cargo.toml --bin export-openapi > packages/contracts/openapi.json.tmp && mv packages/contracts/openapi.json.tmp packages/contracts/openapi.json && pnpm dlx openapi-typescript packages/contracts/openapi.json -o packages/contracts/src/api.d.ts"
  }
}
```

`packages/contracts/package.json`
```json
{
  "name": "@app/contracts",
  "version": "0.0.0",
  "private": true,
  "main": "src/index.ts",
  "types": "src/index.ts"
}
```
`packages/contracts/src/api.d.ts` and `openapi.json` are generated by `pnpm codegen:api`
after phase 12. Rust has no `implements` against a TS interface, so the contract flows one
way: Rust handlers to OpenAPI to `api.d.ts`. The one hand-written file gives the generated
schemas the names `nextjs-bootstrap`'s api layer imports from `@app/contracts`
(`ApiErrorBody`, `UserSummary`, `Paginated`, `PaginationMeta`); without it a sibling web app
improvises its own aliases. It holds aliases only, never a shape of its own:

`packages/contracts/src/index.ts`
```ts
// Short names for the generated schemas (src/api.d.ts, written by `pnpm codegen:api`).
// The axum handlers own these shapes; edit the Rust DTOs and regenerate, never this file's targets.
import type { components } from "./api";

export type { components, paths } from "./api";

type Schemas = components["schemas"];

export type ApiErrorBody = Schemas["ErrorBody"];
export type PaginationMeta = Schemas["PaginationMeta"];
export interface Paginated<T> {
  data: T[];
  pagination: PaginationMeta;
}
/** The client view of the seeded `user` domain; nextjs-bootstrap's api layer imports it by this name. */
export type UserSummary = Schemas["ClientUserRes"];
```

Write it in phase 12, after the first `pnpm codegen:api` (it imports `./api`). It compiles
only once `ErrorBody`, `PaginationMeta` and `ClientUserRes` are in the document, which the
seeded `user` domain guarantees; a different seed domain renames `ClientUserRes` here.
`codegen:api` writes through a temp file: a plain `> openapi.json` truncated the committed
file to empty whenever `cargo` failed (measured 2026-11-30 with `cargo` off PATH).
Verified 2026-11-30: `pnpm --filter web exec tsc --noEmit` and `pnpm --filter web build`
pass with `apps/web/src/api/types.ts` re-exporting these four names from `@app/contracts`.

If a `pnpm-workspace.yaml` or root `package.json` already exists (a sibling bootstrap
wrote it), merge: add the missing `packages:` globs and the `codegen:api` script, and
leave every other key alone. Never rewrite either file wholesale.

---

## Converting standalone to monorepo later

`git mv Cargo.toml Cargo.lock migration src tests docker apps/api/` (after `mkdir -p
apps/api`), then apply the monorepo deltas: the two `.env` paths (config-env.md), the
Dockerfile `COPY apps/api .` lines and compose `dockerfile:` path (infra.md),
`.dockerignore` / `.gitignore` globs (infra.md, config-env.md), `export-openapi` plus
`default-run` (openapi.md), and the repo-root pnpm files above. Repo-root `.env*`,
`.gitignore`, `.dockerignore` and `docker-compose.yml` stay where they are.

## Gate

Standalone: `Cargo.toml` (with `[workspace]` and `default-members`) and
`migration/Cargo.toml` exist at the repo root, plus the two placeholders. No `apps/`.

Monorepo: the same under `apps/api`, plus repo-root `pnpm-workspace.yaml`, root
`package.json` and `packages/contracts/package.json`. `pnpm -r ls` lists `monorepo-root`
and `@app/contracts` only (proves `apps/api` is not a pnpm member).

Both: `cargo metadata --no-deps --format-version 1` (monorepo: add
`--manifest-path apps/api/Cargo.toml`) exits 0 and lists `api` and `migration`.

## Idempotency

An existing `Cargo.toml` that already depends on `axum` and `sea-orm` means the api is
bootstrapped: mark phase 1 `skipped` and check the later phases one by one. An existing
`Cargo.toml` for some other crate is not ours to rewrite; stop and ask.
