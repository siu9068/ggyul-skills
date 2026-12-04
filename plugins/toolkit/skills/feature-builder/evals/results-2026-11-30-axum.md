# feature-builder on an axum + SeaORM project, 2026-11-30

Target: the api-creator-bootstrap rust-axum sandbox after generation (api-creator, test-checker and
the in-repo axum-migration installed). Prompt: coupon issuing (admin create with unique code,
discount 1-100, expiry; user issues once; expired coupons refused), backend only, pre-approved.

Run 1 (axum-migration not yet installed by the bootstrap): PASS on everything except the migration
gate, which could not run.

Run 2: PASS. Chain feature-builder, then api-creator in a subagent, which followed axum-migration and
returned `verdict: safe`, `applied: false`; the orchestrator applied and round-tripped the migration.
Re-run by the grader: fmt, clippy `-D warnings`, `cargo test` (20 tests) green; admin create 201,
duplicate code 409 `COUPON_CODE_TAKEN`, issue 201, re-issue 409 `COUPON_ALREADY_ISSUED`, expired 400
`COUPON_EXPIRED`, discount 0 400 `VALIDATION_FAILED`, no admin paths in the client OpenAPI document.
18 turns, 9 min, $2.31.

Applied from the critique: the axum completion line lists `cargo fmt --check` and uses api-creator's
order (fmt, clippy, test, build).

Open, not fixed: feature-builder links into `../spec-implementer/references/`, so installing it alone
breaks those links; the GATE 4 self-update let a subagent write an unconfirmed `assumed` decision
into api-creator's Appendix A; a single-task plan still fans out to a subagent.

Follow-up the same day: the spec-implementer link is fixed. feature-builder ships byte-identical copies
of `classifying.md` and `dispatching.md` in its own `references/` (the source stays in spec-implementer,
which `artifact-build-ingest` links to by path); `evals/check-shared-refs.sh` fails when they drift.
Every relative link resolves from a copy of feature-builder alone (8 links, 0 broken).

Automated the same day: `.githooks/pre-commit` copies a staged spec-implementer change into these copies and blocks a copy-only edit; `.github/workflows/skill-checks.yml` runs `check-shared-refs.sh` on every push. The server PID is now the launch `$!`, never the port listener (a published port resolves to Docker Desktop).
