---
name: test-generator
description: >-
  Writes unit/integration tests and mock data for existing code: 'write tests', 'unit test', 'mock
  data', 'coverage', '테스트 작성', '커버리지'. Generates unit tests, integration tests, and mock data by
  analyzing existing code and test conventions. Auto-detects test framework, follows project
  patterns, covers happy path, edge cases, and error scenarios. Use when user says 'write tests',
  'test', 'unit test', 'integration test', 'mock data', 'fixture', 'coverage', '테스트', '테스트 작성',
  '목데이터', '커버리지'. Not for E2E story/scenario tests — that's the e2e-generator skill.
  Not for covering a whole project with tests from plan to report: that is test-suite.
---

# Test Generator

Detect conventions, analyze target code, generate comprehensive tests.

## Step 1: Detect Test Environment

```bash
# Find test framework config
ls jest.config* vitest.config* .mocharc* pytest.ini setup.cfg pyproject.toml karma.conf* go.mod build.gradle* pom.xml Cargo.toml *.csproj Gemfile 2>/dev/null
# Find existing tests
find . -path ./node_modules -prune -o -path ./vendor -prune -o -path ./target -prune -o \( -name "*.test.*" -o -name "*.spec.*" -o -name "test_*" -o -name "*_test.*" -o -name "*_spec.rb" -o -name "*Test.java" -o -name "*Test.kt" -o -name "*_test.go" \) -print 2>/dev/null | head -20
# Find test utilities
find . -path ./node_modules -prune -o -path ./vendor -prune -o \( -name "testUtils*" -o -name "helpers*" -o -name "fixtures*" -o -name "factories*" -o -name "conftest*" -o -name "testdata" -o -name "testcontainers*" \) -print 2>/dev/null | head -10
```

## Step 1.5: Import Path Safety Check

Before writing any import in a generated test, check how the project's **existing** tests import shared test infrastructure (helpers, fixtures, factories, test DI setup):

1. Grep 2-3 existing test files for how they import the test-utility module.
2. Identify the pattern: **barrel/index export** (`import { helper } from '@scope/testing'`) vs **deep path** (`import { helper } from '@scope/testing/unit/helper'`).
3. If the project's tests use barrel exports for test infra, import from the barrel only. Deep-importing internal files can pull in unrelated modules with side effects (e.g. DB bootstrapping, runtime-only APIs missing from the test environment) and can duplicate DI/module contexts across test files.
4. If a needed symbol isn't exported from the barrel, don't deep-import around it — add it to the barrel (matching the project's existing conventions) or ask the user how it should be exposed.
5. If the project has no barrel convention, follow whatever direct/relative import style its tests already use.

Read 2-3 existing test files to extract:

- Import style (relative vs alias)
- Assertion library (expect, assert, chai)
- Mock/stub patterns (jest.mock, sinon, unittest.mock)
- Test structure (describe/it, test(), def test\_, class Test)
- Naming convention (camelCase, snake_case, descriptive strings)
- Setup/teardown patterns (beforeEach, setUp, fixtures)

**If no existing tests found:** Ask user for preferred framework, or default to:
| Language | Default Framework |
|----------|------------------|
| TypeScript/JavaScript | Vitest |
| Python | pytest |
| Go | testing (stdlib) |
| Java | JUnit 5 |
| C# | xUnit |
| Ruby | RSpec |

## Step 2: Analyze Target Code

For the file/function to test, extract:

1. **Public API**: Exported functions, class methods, endpoints
2. **Input types**: Parameters, request body, query params
3. **Output types**: Return values, response shape, side effects
4. **Dependencies**: External calls, DB queries, API calls (need mocking)
5. **Branch logic**: if/else, switch, try/catch, early returns
6. **Edge cases**: null/undefined, empty arrays, boundary values, type coercion

## Step 2.1: Coverage Gap Analysis

When a test file already exists for the target source, detect **newly added methods that lack test coverage** and fill the gaps.

### Procedure

1. **Extract public API**: List all public methods/functions from the source file
2. **Locate test file**: Find the corresponding test file using the project's naming convention (e.g., `*.spec.ts`, `*.test.ts`, `test_*.py`, `*_test.go`, `*Test.java`)
3. **If test file exists — run gap analysis**:
   - Extract tested method/function names from test grouping constructs (`describe`, `test_*`, `func Test*`, `@Test`, `class Test*`)
   - Compare against source public methods to identify **uncovered methods**
   - Generate tests for uncovered methods following the existing test file's patterns (imports, mock setup, naming style, setup/teardown)
4. **If no test file exists**: Follow Step 3's standard test generation flow
5. **Dead test detection**: Flag test blocks that reference methods no longer present in the source file

### Gap Analysis Output

```
COVERAGE GAP ANALYSIS
=====================
Source: [source file path]
Tests:  [test file path]

Covered: [N]
  - methodA ✅
  - methodB ✅

Uncovered: [M] ← generate tests
  - methodC ❌ (newly added)
  - methodD ❌ (newly added)

Dead tests: [K] ← review for removal
  - oldMethodE (no matching source method)
```

### Guidelines

- Reuse the existing test file's setup/teardown, mock configuration, and module structure
- Insert new tests within the existing grouping structure — do not append isolated blocks at the end of the file
- Add any new mock declarations alongside existing ones in the setup section

## Step 2.5: Risk-Based Test Planning

For each target, identify applicable risk triggers. Mark N/A for inapplicable categories. Use the "What to Test" column to guide test case generation:

| Risk Category                  | Trigger Examples             | Priority | What to Test                                                                                                          |
| ------------------------------ | ---------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------- |
| **Concurrency / shared state** | async, caches, globals       | Critical | Simultaneous calls, shared state mutation, callback ordering                                                          |
| **Resource usage**             | files, sockets, DB, timers   | Critical | Handles/connections closed after use; repeated calls don't leak; cleanup on error path                                |
| **Persistence / transactions** | —                            | Critical | Partial failures leave consistent state; transactions rollback; no silent data drop                                   |
| **Security surface**           | user input, auth, file paths | Critical | Reject injection payloads (SQL, XSS, command); enforce auth on protected paths; sanitize file paths                   |
| **Numeric / time handling**    | —                            | High     | Off-by-one at boundaries, integer overflow/underflow, float comparison (epsilon), timezone conversion, DST, leap year |
| **Text / encoding**            | —                            | High     | UTF-8 multibyte, emoji, null bytes, control characters, mixed encodings, max-length strings                           |
| **External I/O**               | network, disk, APIs          | High     | Network timeout handling, permission denied, disk full, connection reset recovery                                     |
| **Complex structures**         | —                            | Medium   | Empty input, single element, deeply nested (10+ levels), circular refs, very large (10k+ items)                       |
| **State lifecycle**            | —                            | Medium   | Valid transitions succeed, invalid transitions rejected, lifecycle (init → active → disposed)                         |
| **Error propagation**          | —                            | Medium   | Errors bubble with correct type/message, error chains preserved, custom errors distinguishable                        |

**Output:** Before writing tests, produce a brief risk assessment noting which triggers apply and which are N/A.

## Step 3: Generate Tests

### Test Structure Template

Follow the project's existing pattern. If no pattern exists, use:

```
[Test file]
├── Imports & setup
├── Mock declarations (if dependencies exist)
├── describe "[Module/Function name]"
│   ├── describe "[method name]" (if class)
│   │   ├── test "returns X when given valid input" (happy path)
│   │   ├── test "returns Y when given edge case" (boundary)
│   │   ├── test "throws Z when given invalid input" (error)
│   │   └── test "calls dependency with correct args" (interaction)
│   └── ...
└── Cleanup / teardown
```

### Coverage Strategy

For each function/method, generate tests covering:

| Category           | Count | Examples                                   |
| ------------------ | ----- | ------------------------------------------ |
| **Happy path**     | 1-2   | Normal input, expected output              |
| **Edge cases**     | 2-3   | Empty input, boundary values, max/min      |
| **Error cases**    | 1-2   | Invalid input, null, throws expected error |
| **Async behavior** | 1     | If async: success + failure paths          |
| **Dependencies**   | 1-2   | Mock returns, mock errors                  |

### Extended Coverage

Add tests for each applicable category from the **Risk-Based Test Planning** table in Step 2.5. Skip inapplicable categories with brief justification.

### Naming Convention

Match project style. If none:

- **JS/TS**: `"should [verb] when [condition]"` or `"[verb]s [result] when [condition]"`
- **Python**: `def test_[function]_[scenario]_[expected]():`
- **Go**: `func Test[Function]_[Scenario](t *testing.T)`

### Integration & Contract Tests (When Applicable)

Generate integration tests when the target involves external boundaries:

| Boundary              | Test Approach                                                                   |
| --------------------- | ------------------------------------------------------------------------------- |
| **API endpoints**     | Status codes, headers, auth enforcement, request/response schema validation     |
| **Database**          | Transaction commit/rollback, constraint violations, isolation behavior          |
| **Message queues**    | Publish/consume round-trip, retry behavior, dead letter handling                |
| **Filesystem**        | Read/write with temp dirs, permission errors, path edge cases (spaces, unicode) |
| **External services** | Mock/fake by default; use sandbox only if already configured in project         |

### Regression Tests

When a known bug is described or discovered:

1. **Reproduce first**: Write a test that fails with the bug present
2. **Fix**: Apply the minimal fix
3. **Guard**: Keep the test as a permanent regression guard
4. **Document**: Add comment `// Regression: [bug description] - [date or issue ref]`

## Step 3.5: Mock Strategy

Core rules, non-negotiable:

1. **Never mock the layer under test** — if the service is mocked in a service test, the test verifies nothing.
2. **Mock at the boundary the project's existing tests mock at** (typically the layer directly below the unit under test: repository/external API for a service, service for a controller) — let the actual logic under test execute for real.
3. **No redundant tests for passthrough methods** — a handler/controller that only delegates with no transformation or branching gets at most one delegation-check test, not one per input variant.

Read `references/mock-strategy.md` in full **before generating any mocks** — it covers forbidden vs. correct mock patterns, layer-specific mock rules, passthrough vs. has-logic test sizing, the mandatory test validation checklist, and authorization/permission test boundaries.

## Step 4: Generate Mock Data (if requested)

When user asks for mock/test data:

1. Read the data model (schema, type, interface)
2. Generate realistic data (not "test123", "foo@bar.com"):
   - Names: Use realistic names
   - Emails: Use `@example.com` domain (RFC 2606)
   - Dates: Use relative dates, not hardcoded
   - IDs: Use sequential or UUID format matching project
3. Output format matches project:
   - JSON fixtures → `__fixtures__/` or `fixtures/`
   - Factory functions → `factories/` or inline
   - Python fixtures → `conftest.py`

**Factory pattern preferred over static JSON** when data is used across multiple tests.

## Step 5: Verify

```bash
# Run generated tests
[detected test command] [generated test file]

# Check coverage if available
[detected coverage command] [target file]
```

Report results:

```
TEST RESULTS
============
File: [test file path]
Tests: N passed, M failed, K skipped
Coverage: X% statements, Y% branches

RISK ASSESSMENT
===============
- [x] Concurrency: [tested / N/A - reason]
- [x] Resource cleanup: [tested / N/A - reason]
- [x] Security: [tested / N/A - reason]
- [x] Data integrity: [tested / N/A - reason]
- [x] Numeric/time: [tested / N/A - reason]
- [x] Encoding: [tested / N/A - reason]
- [x] I/O errors: [tested / N/A - reason]

GENERATED
=========
- [x] [N] unit tests for [target]
- [x] [M] edge case tests
- [x] [K] error handling tests
- [x] [J] integration tests (if applicable)
- [x] [L] regression tests (if applicable)
- [x] Mock data: [fixture file or inline]
```

If tests fail, fix them. Generated tests must pass.

## Rules

1. Always read existing tests first — match project conventions exactly
2. Never import from test files — only from source files
3. Mock external dependencies by default; integration tests allowed only with local/in-memory or existing test environments — never hit production
4. Use `@example.com` for email fixtures, `example.com` for URL fixtures
5. Generated tests must run and pass — verify before reporting done
6. Never test private/internal methods directly — test through public API
7. One assertion concept per test — avoid multi-purpose test functions
8. Test file location must match project's test directory structure
9. Include both positive and negative test cases for every function
10. Tests must be isolated and order-independent — reset global state, clean up side effects in teardown
11. Avoid time-based flakiness: use fixed clocks, fake timers, or time helpers for time-dependent logic
12. Use stable assertions: prefer error codes/enums or message substrings over exact error text matching
13. If logging is part of the public contract, assert on log calls; otherwise do not assert on log output
14. Performance tests: only add if project has an existing performance harness — avoid raw timing assertions
15. Security tests: always include injection/sanitization tests when target processes user input
16. Regression tests: for any known bug, write a reproducing test before fixing
17. **Follow Step 3.5 Mock Strategy** — never mock the layer under test; every test must verify real business logic; pass all three validation checklist questions before finalizing
18. **Run Coverage Gap Analysis on existing test files** — when the target source file already has a test file, always perform Step 2.1 gap analysis. Detect newly added public methods that lack test coverage, generate tests following the existing file's patterns, and flag dead test blocks for methods no longer in source
19. **No redundant handler passthrough tests** — when a handler/controller method only delegates to a service with no transformation or branching, generate at most one delegation-check test. Never generate input-variant tests (e.g., "update name only", "update phone only") for passthrough methods. Only methods with real logic (type conversion, parameter extraction, conditional branching, response manipulation) warrant per-branch tests. See Step 3.5 "Handler Passthrough Test Value Assessment" for detailed criteria
20. **Barrel Import Path Safety** — Follow Step 1.5 import-path check before writing test imports; prefer the project's barrel exports over deep imports, and never polyfill around a broken import path.

## Error Recovery

| Failure                                    | Action                                                                          |
| ------------------------------------------ | ------------------------------------------------------------------------------- |
| No test framework detected                 | Ask user, or suggest default for language                                       |
| Target code has no types                   | Infer from usage, note uncertainty in test comments                             |
| Tests fail after generation                | Debug and fix — never deliver failing tests                                     |
| Circular dependencies in mocks             | Restructure mocks, use dependency injection pattern                             |
| Complex class hierarchy                    | Focus on leaf classes first, mock parent behavior                               |
| Concurrency tests flaky                    | Use deterministic scheduling (fake timers, controlled async); avoid real delays |
| Integration test env unavailable           | Fall back to unit tests with mocks; note skipped integration scope              |
| Security test payloads blocked             | Use allowlisted test payloads; document which injections were tested            |
| Large dataset tests slow                   | Use representative subset; note full-scale was not tested                       |
| Time-dependent tests fail across timezones | Use UTC fixtures and fixed clock; never rely on system timezone                 |
| Test fails with `ReferenceError` for a Web/runtime API (e.g. `crypto`, `File`) at import time | **DO NOT** polyfill it. This is a barrel anti-pattern — the barrel re-exported a module with runtime side effects. Follow Step 1.5 import-path check: import the specific symbol via its direct/subpath import instead of the barrel. |
