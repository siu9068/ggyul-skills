# Survey: counting what exists

Each kind below is something a user or another system can observe, so each one can break. For every
kind in scope, run a search that fits the stack, count the hits, and write both into `survey`. The search
finds candidates and reading settles the number: several hits can be one item (two calls to one
file store are one `external`), and an item can have no hit (the anonymous visitor is a `role`).
`how` gives the search and what reading changed:

```json
"survey": {"endpoint": {"count": 21, "how": "grep -rnE '@(Get|Post|Put|Patch|Delete)\\(' apps/api/src | wc -l"}}
```

The examples are starting points. Read a few hits and a few files the search missed before you trust
the count: routes registered in a loop, screens declared in a route table, and commands built from a
macro are the usual misses. When routing is one expression that no search can split, such as a
single regular expression, count the operations by reading it and say so in `how`.

`rule`, `module` and `flow` are found by reading. Their `how` lists what you read:

```json
"rule": {"count": 12, "how": "README.md 규칙 절, app/rules.py 상수, app/main.py의 가드와 Field 제약을 읽음"}
```

| Kind | What it is | Where to look |
|---|---|---|
| `endpoint` | One HTTP, gRPC, GraphQL or WebSocket operation, method and path. A library's public function that does I/O, and a plugin entry point, count here too | Router and controller declarations, OpenAPI and proto files, `Router::new().route`, `@app.get`, `urls.py`, resolver maps, the package's exports |
| `screen` | One page or route a person opens | File based routes (`app/**/page.tsx`, `pages/`), router tables, navigation graphs |
| `command` | One CLI subcommand a person types. A binary with no subcommands is one command. Starting a server is not a command, and neither is the usage message | `clap` derive enums, `argparse` subparsers, `click`/`typer` commands, `commander` calls, match arms on the first argument |
| `job` | Work that starts by itself: cron, queue consumer, scheduled task | Scheduler decorators, queue worker registrations, cron files, workflow definitions |
| `event` | A message the system publishes or handles, and each webhook it receives | Event emitter calls, topic names, webhook handlers |
| `module` | A group of logic worth testing alone: a parser, calculator, validator, mapper. One item per file or per cohesive group in a file, not per function | Code other code calls whose result depends only on its input |
| `rule` | One promise that can be kept or broken by itself: a limit, a cutoff, a fee, an eligibility check, an input constraint, a refusal with its own error code. A constant and the guard that enforces it are one rule. A sentence with two independent promises is two rules. Generic behaviour of the entry layer (unknown route, malformed body, usage message) is a rule too | The README and specs, constants, guard clauses, validation schemas, conditionals in services. Name it in domain words |
| `state` | One field that moves through named states with a lifecycle: three or more values, or two when the move is one way and matters (draft to published, active to revoked). A plain on/off flag is a rule | Enum columns, status fields, state machine definitions. One item per field |
| `role` | One kind of actor with its own permissions, including the anonymous visitor. A tool with no notion of permission has none: count 0 | Guards, policies, middleware, permission tables |
| `flow` | A journey across several entry points. Comes from scenarios.md, not from a search | `source` is the document or entry file the journey starts from |
| `external` | A system outside the process: database, cache, queue, third party API, file store, mail | Client construction, connection settings, SDK imports. One item per system |
| `data` | What the database itself promises: one item per table or collection that has constraints (unique, foreign key, not null, check), and one for the migration chain | Migration files, DDL, ORM models and their constraint declarations |
| `config` | One setting that changes behaviour: an environment variable, a feature flag, a config key with a default | `process.env`, `os.environ`, `std::env::var`, settings classes, flag lookups. Skip pure connection strings, which belong to `external` |

An item:

```json
{"id": "EP-012", "kind": "endpoint", "name": "POST /loans", "source": "apps/api/src/loans/loans.controller.ts:41", "risk": "high"}
```

`id` is a kind prefix and a number and never changes once written. The prefixes are EP, SCR, CMD,
JOB, EV, MOD, RU, ST, RO, FL, EX, DA and CF. `source` is a file that exists, with an optional line: the code
that implements the item, or the document that promises it when no code does. `risk` is `"high"` or
`"normal"`. High marks money, permissions, data loss and anything that cannot be undone, and the
write stage does those first.

Four optional fields each hold a reason, and the gate accepts the item because of it:

- `exclude`: the item gets no test at all, such as generated code.
- `no_failure`: an endpoint, command, flow, state, rule or external system with nothing to refuse
  or no way to fail, such as a health check. Only a happy case is required.
- `public`: a high risk endpoint, screen or command that every role may use, the anonymous visitor
  included. No permission case is required.
- `standalone`: an endpoint, screen or command that belongs to no journey, such as a health check or
  a version command. It need not appear in a scenario.

## Out of scope

This suite proves that the product does what it says. It does not attempt load and capacity
testing, penetration testing, or an accessibility audit, and plan.md says so in one line. What the
product states as a promise is in scope and becomes a `rule`: a response time budget, a rate limit,
an audit record that must be written, tenant isolation, keyboard operation of a core screen.

## Choosing tools for a level that has none

Prefer what the project already uses. A project with no dependencies stays that way when the
language ships a runner: `node --test`, `cargo test`, `go test`, `unittest`. Otherwise:

| Stack | Unit and integration | HTTP and scenario | Browser E2E |
|---|---|---|---|
| Python | pytest | httpx or the framework test client | playwright for Python |
| Node, TypeScript | vitest, or jest when the framework ships it (NestJS, older CRA), or `node --test` in a dependency free project | supertest or the framework inject, or `fetch` against a server on port 0 | @playwright/test |
| Rust | `cargo test` | `tower::ServiceExt::oneshot` or `reqwest` against a spawned server. For a CLI, `std::process::Command` on the built binary | playwright from a Node sidecar |
| Go | `go test` | `net/http/httptest` | playwright |
| JVM | JUnit 5 | MockMvc, RestAssured or Ktor testApplication | playwright |
| Other | the language's standard runner | the framework's in-process client | playwright |

A stack in `project.stacks`:

```json
{"id": "api", "path": "apps/api", "language": "typescript", "framework": "nestjs",
 "tools": {"unit": {"name": "jest"}, "integration": {"name": "jest"}, "scenario": {"name": "supertest", "install": true},
           "coverage": {"name": "jest --coverage"}},
 "commands": {"unit": "pnpm --filter api test"}}
```

`name` may list several tools a level needs together ("pytest, httpx"). `"install": true` means
at least one of them is not in the project yet. A framework's test client often needs a package of
its own, such as httpx for FastAPI's `TestClient`: list it.

`tools.coverage` names the coverage tool so the report can state line coverage. For a full suite, when it is a
package the stack lacks (pytest-cov, @vitest/coverage-v8), add it with `"install": true`. When it
is built into the runner (`node --test`, `go test`), name the flag and install nothing.
For a subset, use existing coverage tools with the same test filters. Leave coverage unmeasured if that is impossible.
