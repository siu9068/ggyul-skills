---
name: test-checker
description: Audit and fill gaps in this project's existing {{TEST_FRAMEWORK}} unit tests — detect the test conventions, find uncovered methods / missing edge cases / dead tests, and add or strengthen tests to match. Trigger on {{TEST_TRIGGER_PHRASES}}, or when "test-checker" is mentioned. Do NOT use to scaffold a brand-new API (that is the sibling `api-creator` skill), nor to write E2E suites from scratch.
---

# Test Checker

Detect this project's test conventions, analyze the target code, then **audit and fill** its unit tests.
This skill maintains tests for code that already exists — it does not create new API code.

## Quality rules — one source of truth, shared with api-creator

The TDD quality rules for this project live in the sibling **`api-creator` skill:
`.claude/skills/api-creator/SKILL.md`, its "Quality rules" section**. Read that section and follow it; do
**not** restate or fork it here, and do **not** list what it contains — an inventory of rules that live in
another file goes stale the first time that file is tailored, and nothing checks it. Both skills were
generated from the same project recipe, so that section is the single authority for the whole project's
test discipline — keeping it in one place is what stops the two skills from drifting apart.

## Step 1 — Detect the test environment & conventions

Stack: {{TEST_FRAMEWORK}} ({{LANGUAGE}} / {{FRAMEWORK}}). Find existing test files ({{TEST_FILE_GLOB}}) and
the test utilities ({{TEST_HELPERS}}). **Read the existing test files — up to three, and all of them if
there are fewer** — and extract, so new tests match exactly:

- import style (relative vs alias)
- mock/stub pattern
- test structure (grouping/nesting, setup blocks)
- setup/teardown idiom

Tests are written to the installed major's idioms (`api-creator` Appendix A "Framework version +
version-locked idioms"): never a newer major's API, never one this major removed.

**Scope:** use the named file, feature or domain. Clarify ambiguous scope. Only edit tests
when asked to add or improve them. In audit mode return findings without changes.
Never edit production code as part of a test audit.

**Respect this project's test bar (Appendix A "Coverage bar"):** audit and fill only the layers this
project actually tests — do not add tests for layers it deliberately leaves untested.

## Step 2 — Analyze the target & identify gaps

From the file/functions under audit, extract: public API (exported functions, methods, endpoints);
input/output types and side effects; dependencies (the mock targets); branch logic (if/switch/try/early
return); edge cases (null/empty, boundary values, type coercion).

### 2.1 Coverage gap & edge-case analysis

1. Extract every public method/function from the source.
2. Extract the tested method names from the corresponding test file's blocks → diff → **uncovered methods**.
3. For covered methods, find **missing edge conditions vs. the branch logic** (null/empty, error paths,
   state combinations).
4. **No test file** → record the gap; add a minimal skeleton test file **only for layers the project's
   test bar covers** (Appendix A "Coverage bar") — never for a layer this project deliberately leaves untested.
5. **Dead-test detection** → flag test blocks referencing methods no longer in the source.

## Step 3 — Fill & report

Report uncovered behavior, weak assertions, obsolete tests and duplication by location.
When authorized, add or strengthen tests for those gaps. Keep smoke tests and obtain approval
before deleting existing tests. Report product issues separately. If no gaps exist, say so briefly.

### Query-shape testing (only if this project's data layer uses an ORM with raw/QueryBuilder queries)

{{QUERY_TESTING_RULES}}

## Step 4 — Verify

Type check first ({{VERIFY_TYPECHECK}}), then run the tests ({{VERIFY_TEST}}). If a test fails, identify the cause and change only authorized tests. Report production issues. Reproduce
(re-run and read the whole output; a failure that does not reproduce is a flake to isolate, not a pass),
locate (start from your own diff; trace a bad value up to where it is produced), hypothesise one or two
causes with the check that would settle the first, then verify and fix at that source — reverting a fix
that did not clear it before trying the next. Before reporting pass: the command was run after the last
edit, its full output was read, and the claim matches it. No output, no claim.

## Rules

1. Read existing tests first and match this project's conventions **exactly**.
2. Import from the source file, never from another test file — except the shared test helpers Step 1
   found ({{TEST_HELPERS}}), which every test uses the way the existing ones do.
3. Add no production-dependent tests (a shared or production database, a real external service). Whether
   a test opens a database at all is this project's convention, read in Step 1: a suite that runs against
   a throwaway test database gets more of the same, a suite that never opens one gets none. What gets a
   double and what gets the real object is not decided here — it is api-creator's "Quality rules" section,
   per the top of this file.
4. Emails use `@example.com`, URLs `example.com`. Build test data the way this project's existing tests
   build it — {{TEST_DATA_IDIOM}} — never a shape the repo does not use.
5. Demonstrate that a regression test catches the observed failure when reproducible.
   For existing behavior, exercise meaningful boundaries without mutating product code.
6. Test through the public API — do not test private/internal methods directly.
7. One assertion concept per test; no multi-purpose test functions.
8. Tests are isolated and order-independent — reset global state, clean up side effects in teardown.
9. Assert the way this project's existing specs already assert — the thrown exception/error **class**, an
   error code, an enum, a status plus a response field, whichever Step 1 actually read off them. Prefer
   those over exact message strings, so message edits don't break tests; assert on a message only where
   the existing specs already do, and in their form. Do not import an assertion idiom the repo does not use.

<!-- APPENDIX-A:START — project test conventions (source of truth). Rewrite from the confirmed recipe;
     delete subsections that do not apply (e.g. no ORM query-shape rules for a project without an ORM). -->

## Appendix A: {{PROJECT_NAME}} test conventions

### Coverage bar

{{COVERAGE_POLICY}}

### Test helpers & setup

{{TEST_HELPERS_RULES}}

### Mock-data & casting mechanics

<!-- Casting/type-safety and mock-data idioms ONLY (factory vs static data, typed-mock vs raw cast,
     framework-boundary casts). NO mock strategy is restated here: not the per-layer "which layer mocks
     what", and not the project's overall posture either ("this project mocks nothing" is one fact, and
     api-creator's mock table is where it is stated). All of it lives in api-creator's Quality rules,
     referenced at the top of this file. -->

{{MOCK_CASTING_RULES}}

### Verify commands

{{VERIFY_COMMANDS_BLOCK}}

### E2E (if any)

{{E2E_RULES}}

<!-- APPENDIX-A:END -->
