# What each level is for

[Type criteria](../../test-suite-plan/references/types.md) cover all 13 types. For the following
functional cases, choose boundaries as follows.

| Level | Runs | Real | Replaced | Proves |
|---|---|---|---|---|
| unit | One module | Only the module | Everything it calls that does I/O | The logic: branches, boundaries, error values |
| integration | One entry point, once, in process where the wiring allows | Routing, validation, auth, handlers, queries, the database | Third party systems | That one request, command or job does what it says, with its real wiring |
| api | A request to the real route | Request and response handling | Third party systems | The published contract |
| acceptance | An agreed business example | Steps needed by the requirement | Third party systems | The stated outcome and state changes |
| e2e | The built or started system, driven as a user drives it | Everything the project owns | Third party systems, at the network | What only the real artifact shows: pages, navigation, process start, exit codes, files on disk |

When part of the wiring exists only in the process entry, such as file I/O in `main`, a single run
of the binary is an integration test of that command (schema.md states the same rule for the plan).
If the plan names the wrong level, return the case to planning. Keep the selection unchanged.
Use real startup for E2E cases. A direct handler call can test isolated logic, but cannot prove
routing, middleware or serialization. For unit tests replace external I/O and skip service setup.

## Writing each kind of case

- happy: assert the result and the side effect. A create returns the record and a following read
  finds it.
- failure: assert the specific refusal (status code and error code, exit code and message, exception
  type) and that nothing was changed.
- edge: the value at the limit, one inside and one outside. Empty, zero, the maximum length, a
  duplicate, two requests at once where the code has a uniqueness or stock rule.
- permission: each refused role gets the refusal the code defines, and an anonymous caller is
  distinguished from a forbidden one when the code distinguishes them.
- state: one test per allowed transition, one for a refused transition, and, for acceptance or E2E, the whole path to an end state.

## The database

Use the real engine when the project's queries depend on it (JSON columns, upserts, transactions,
constraints). In order of preference: the project's existing test database setup, a container
started by the test run (testcontainers, docker compose) when Docker is available, an embedded or
in-memory mode of the same engine, then a substitute such as SQLite with a note in the output that
engine specific behaviour is not covered. A substitute, or a schema created by an ORM's auto sync
instead of the migrations, cannot prove a `data` item: leave those cases failing as `env` and say
what engine is needed. Give each test a clean state: a rolled back transaction,
truncation, or a fresh schema.

## External systems

Replace them at the network or client boundary with a fake that answers the way the real one does,
and write one case where it fails: timeout, error status, malformed body. Never call a real third
party from a test.

## Time, randomness, concurrency

Inject or freeze the clock (the stack reference names the tool). Seed random generators. For
concurrency, start both operations before awaiting either and assert the invariant, not the winner.

## Scenario tests

One test per scenario case. Steps run in order inside it and share what earlier steps returned. Each
step asserts before the next begins, so a failure names the step. The scenario creates its own users
and data. Name the test after the case title, since one scenario has several cases and every test
name is unique.
