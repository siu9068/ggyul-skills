# Phase 3: Build config

Rust's build config is the two manifests from phase 1 plus a few policies. There is no
tsconfig equivalent to write; this phase checks the decisions and writes them down
where they are not obvious.

## The manifest lines and why they are there

- **`edition = "2024"`** in both crates. The reference code was formatted and linted under
  it, and rustfmt takes its style edition from the crate edition, so keeping 2024 keeps
  `cargo fmt --check` in agreement with the copied files. Edition 2024 needs Rust 1.85;
  the real floor is higher (`rust-version`, next line).
- **`rust-version`** in both crates is the minor of the newest stable Rust, resolved in
  phase 0 (`1.100` on 2026-12-01). It turns a too-old rustc into one plain error before any
  compile (`api@0.1.0 requires rustc 1.94`, measured on 1.93.1 against a 1.94 floor), and
  cargo resolves against it (`Locking 358 packages to latest Rust 1.94 compatible
  versions`, measured 2026-11-30), so a floor on the newest stable is what lets every crate
  land on its newest release. The tree's own minimum is 1.94 (sea-orm 2.0.4); lower the
  line to that only if the project has to build on an older toolchain.
- **`rust-toolchain.toml`** with `channel = "stable"` (layout.md): the toolchain is the
  machine's `stable`, `rust-version` is the floor. Not pinned to an exact version, so
  nobody has to bump it; the builder image pins its own Rust (G12, infra.md).
- **`members = [".", "migration"]`**: one workspace, one `Cargo.lock`, one `target/`.
  The api is a member of its own workspace (the root package). Because `default-members`
  also selects `migration`, plain `cargo run` at the root fails with ``could not determine
  which binary to run ... available binaries: api, migration`` (measured 2026-11-30), so the
  server is always `cargo run -p api`.
- **`default-members = [".", "migration"]`** (G5). Without it, plain `cargo clippy
  --all-targets -- -D warnings` at the root checks only `api` and silently skips the
  migration crate: measured with an unused fn in `migration/`, which passed. With it,
  every plain `cargo build|test|clippy|fmt` covers both crates, and the Dockerfile's
  `cargo build --release --locked` builds both binaries (standalone, infra.md). It is also
  why `cargo add` needs `-p api` (dependencies.md).
- **`publish = false`**: this is an application. It stops an accidental `cargo publish`.
- **`[lib] name = "migration"`** in `migration/Cargo.toml`: the api's tests import
  `migration::Migrator`, and the same crate also has `src/main.rs` (the CLI). One package,
  a library and a binary, both named `migration`.
- **`default-run = "api"`**, monorepo only, added in phase 8 together with
  `src/bin/export-openapi.rs`. A second binary in the `api` package makes even `cargo run -p api` ambiguous.
- **`Cargo.lock` is committed.** It is what `--locked` in the Dockerfile checks, and the
  only thing that makes the image reproducible under caret requirements.

## Formatting and lints: defaults, no config files

- `rustfmt`: no `rustfmt.toml`. The default style is the one every Rust reader already
  knows, and edition 2024 in `Cargo.toml` selects the 2024 style edition. Gate command:
  `cargo fmt --check`.
- `clippy`: no `clippy.toml`, no `[lints]` table, no crate-level `#![deny]`. The gate is
  `cargo clippy --all-targets -- -D warnings`: the default lint set, warnings as errors.
  `--all-targets` includes `tests/` and `src/bin/`.
- The only `#![allow]` in the scaffold is `#![allow(dead_code)]` in `tests/common/mod.rs`
  (testing.md explains why). Do not add others to make the gate pass.

## No Makefile, no justfile, no cargo aliases

Every command this project needs is one cargo call: `cargo run -p api`, `cargo test`,
`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
`cargo run -p migration -- up`. A wrapper would hide the real command from the reader and
add a tool to install. Cargo aliases (`.cargo/config.toml`) were ruled out for the same
reason. The commands go in the project README or AGENTS.md when the user wants them
written down, as plain cargo lines.

## Readability rules for the code this skill writes

Readability is the user's first priority. The reference files hold code in this style;
keep it when adapting a line:

- Plain functions and plain structs. No traits with one implementation, no generic
  parameters a reader has to chase, no builder or macro the std library already covers.
- Names that say what the thing is (`connect_options`, `route_not_found`), one module per
  concern, no `utils.rs`.
- `//` explains why. `///` is public documentation; on a `ToSchema` type it becomes the
  OpenAPI description (G7, openapi.md), so it is written for the API reader.
- Early return over nested `match`; `unwrap_or_else(|err| { log; exit(1) })` at the
  edges (`main.rs`), `?` everywhere else.

## Gate

`cargo metadata --no-deps --format-version 1` (monorepo: from `apps/api`) shows both
packages with `"edition":"2024"` and `"rust_version"` on `RUST_STABLE`'s minor (`"1.100"` on 2026-12-01), and both in
`workspace_default_members`. `rust-toolchain.toml` says `channel = "stable"`. No
`rustfmt.toml`, `clippy.toml`, `Makefile`, `justfile` or `.cargo/config.toml` was created.
Do not run `cargo fmt --check` or clippy here: `src/` holds only the phase 1 placeholder.
The real lint gate is the end of phase 9 (first full compile) and phase 13.
