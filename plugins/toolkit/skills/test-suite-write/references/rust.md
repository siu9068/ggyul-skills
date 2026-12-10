# Rust

Red proof runs: `cargo test --no-fail-fast` over all targets into one `.txt` is one log. Check the
restored file against your copy, which already holds the appended test module.

Runner: `cargo test`. Result file: save the text output,
`cargo test --no-fail-fast --test integration_commands > docs/test/runs/<stack>-<level>.txt 2>&1`,
which `suite.py ingest` reads, failure messages included. Redirect instead of piping to `tee`, which
would replace cargo's exit code. One command per level: `--lib --bins` for unit tests in source
files, and `--test a --test b` naming every file under `tests/` that belongs to the level. A failing
run exits 101. With cargo-nextest installed, `cargo nextest run --profile ci` writes JUnit XML when
`.config/nextest.toml` sets `[profile.ci.junit] path`. Coverage: `cargo llvm-cov` when installed. Do
not install cargo subcommands without asking.

- unit: `#[cfg(test)] mod tests` appended at the bottom of the file under test, the house style for
  Rust and the only way to reach private functions. This is the one edit to a product file the
  skill allows: add the module at the end and change nothing above it.
- integration and scenario: files under `tests/`, one per area, with shared helpers in
  `tests/common/mod.rs`. Each file is its own crate and sees only the public API, so the app needs a
  `lib.rs` that exposes the router or the command entry. If it has only `main.rs`, test it from
  outside by running the built binary or the started server, and put unit tests in a test module
  inside `main.rs`.
- Axum: build the router as production does and call it with `tower::ServiceExt::oneshot`, reading
  the body with `http_body_util::BodyExt`. For flows that need cookies or several calls, bind
  `TcpListener` to port 0, spawn the server and use `reqwest`.
- Actix: `actix_web::test::init_service` and `call_service`.
- Async: `#[tokio::test]`. Use `flavor = "multi_thread"` only when the code needs it.
- Database: `#[sqlx::test]` gives each test its own migrated database. Otherwise testcontainers, or
  a transaction rolled back at the end.
- CLI: run the built binary with `std::process::Command::new(env!("CARGO_BIN_EXE_<name>"))` and a
  directory under `env!("CARGO_TARGET_TMPDIR")`, which needs no crate. Use `assert_cmd`,
  `predicates` and `tempfile` when they are already dev dependencies or the plan lists them.
- Third party HTTP: wiremock or httpmock. Time: pass a clock in, or `tokio::time::pause()` for timers.
- Table tests: a loop over cases with the case named in the assert message, or rstest when it is
  already a dependency.
- `test_name` form: the function name. `cargo test` prints `path::to::name` and no file, and the
  match is on the last part, so every test function in the crate needs its own name. Prefix the
  case id: `tc045_duplicate_loan_is_refused`.
- The first `cargo test` writes `Cargo.lock` when the project has none. Name it in your output.
