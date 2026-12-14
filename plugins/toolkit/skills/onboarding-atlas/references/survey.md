# Surveying a repository

Collect facts with source paths and a separate inventory of identities. Read in this order: it moves from cheap and
broad to expensive and specific. For a repo under about 50 source files, skip the ordering and read
every file; the tables below then serve as a checklist of what to write down.

## 1. Inventory

`atlas.py survey` writes a Markdown table. Use the same in-memory index from Python when copying repetitive rows. Point `PYTHONPATH` to `$SKILL/scripts` and call `inventory.collect(Path(repo))`. It returns the identities with source references and the column metadata keyed by `table.column`. Do not execute project code to build this inventory.

- `surfaces.py` recognizes literal Nest controllers under a main entry point, Next app pages and Typer commands from project scripts. A controller declaration does not by itself establish reachability. Trace module imports and guards. Cite the route decorator, page export or command decorator in each row and the corresponding declaration in each chart entry.
- `entities.py` reads TypeORM decorators, inherited fields, explicit joins, literal enums and constant objects. Verify naming strategy, driver types, unique constraints and migrations separately. The declared schema alone cannot establish the live database state.
- `inventory.py` also recognizes simple Python SQLite DDL, direct environment lookups and selected validation declarations. It lists status fields for investigation. Match actual state writers, including assignments to other fields. Environment names alone do not establish requiredness.
- Computed registrations, multiple app roots, dynamic SQL, helper functions and unsupported frameworks can be ambiguous or absent. Compare the candidates with the actual code. Resolve mismatches before confirmation. Document omissions individually. A blank list never proves absence.

- `git ls-files | wc -l`, top-level folders, and file counts per folder. Skip `node_modules`, build
  output, lock files, vendored and generated code.
- Manifests: `package.json`, `pnpm-workspace.yaml`, `pyproject.toml`, `go.mod`, `Cargo.toml`,
  `build.gradle`, `pom.xml`, `Gemfile`. They give the stack and, in a monorepo, the list of apps.
- `README*`, `docs/`, `CLAUDE.md`, `AGENTS.md`, ADRs. Use them for intent and vocabulary. Where they
  disagree with the code, use the code and cite the discrepancy in `pitfalls`.
- A `docs/` folder given over to one subject, or a rules section in `CLAUDE.md`, marks a mechanism the
  team cares about. Use it as a map to the code paths, then confirm each claim in the code that runs:
  such documents and the comments that copy them go stale.
- `docker-compose*.yml`, `Dockerfile`, `.github/workflows/`, `infra/`, `terraform/`, `serverless.yml`,
  `k8s/`. These name the databases, queues and outside services, and the deploy path.
- `.env.example` and config loaders for environment variable names. Never open a real `.env`.

## 2. Facets

List identities for each facet directly from the code before drafting. Use full paths and methods. Include prefixes, versions, route exceptions, generated join tables and role scopes where they apply.

| Facet | Where it lives | Count by |
|---|---|---|
| Tables and columns | ORM entities and models (`@Entity`, `class X(Base)`, `schema.prisma`, `models.py`, `*.sql`, migrations) | entities or `CREATE TABLE` |
| Relations | foreign keys, `@ManyToOne`, `relationship(`, `references` | read |
| Endpoints | controllers and routers (`@Get(`, `@Post(`, `router.get(`, `@app.route`, `urls.py`), webhooks, GraphQL resolvers | route decorators or registrations |
| Screens | route folders (`app/**/page.tsx`, `pages/`, router config), navigation graphs, storyboards; for a CLI, command definitions (`@app.command`, `add_parser`, `program.command`) | page files, route entries, or commands |
| Roles and rules | role enums, guards, middleware, policies, decorators such as `@Roles(`, route-to-role maps in the front end, checks inside services (`if user.role`, ownership comparisons) | enum values |
| State machines | a field holding one of a fixed set of named values that the code moves between: enums named status, state, phase or step, one- or two-letter code columns, and every place that assigns them; transition tables; cron jobs and webhooks that move state | such fields, leaving out counters, messages, and flags set once and never set back |
| Business flows | service methods with branches on role, status or a result (`if user.role`, approval or review steps, "pending" records waiting for someone), jobs that decide what to do with each row | read; describe each in `process` or a separate `extra` panel |
| Request pipeline | per app, everything a request passes before and after its handler, in order: global and route middleware, guards, interceptors, pipes and body validation, then the error handlers that turn exceptions into statuses (`app.use`, `useGlobal*`, `APP_GUARD`/`APP_PIPE`/`APP_FILTER`, `@UseGuards`, `@UsePipes`, Express/Fastify hooks, `before_request`, Spring filters and `@ControllerAdvice`, Django middleware) | read; write down each layer and what it answers on failure. Every HTTP chart starts from this list |
| Permission gate | auth guards and middleware in the order they run, then the per-record checks inside services (ownership, membership, visibility filters) | read; becomes `roles.gate` |
| Background work | cron decorators, schedulers, queue consumers, workers, webhooks | read |
| Outside services | SDK imports, HTTP clients, env var names ending in `_URL`, `_KEY`, `_SECRET` | read |
| Rules with numbers | named constants: limits, rates, timeouts, cutoffs | read |
| Cross-cutting mechanisms | what every request or write passes through: validation layers (`ValidationPipe`, schemas, validator or rule engines and their rule catalogs), error to status mapping (exception filters, error handlers), audit logging, transactions, caching, i18n, file storage, idempotency, rate limits, feature flags, tenant scoping. Look in bootstrap, global pipes, filters, interceptors and middleware, shared modules, and folders named `validator`, `policy`, `rules` | list the ids for `coverage.found.mechanisms`; describe each in `process` or a separate `extra` panel |

Permissions and state changes are rarely in one place. The enum tells you the values. The rules are in
guards and inside service methods, as conditions. Read the service methods that write the status field,
and record for each transition who triggers it: a user role, a webhook, a scheduled job.

Find every writer before drawing a machine, not the first one: search the column name and the property
name across every app in the repo, seeders, CLI scripts, raw SQL, repository `update` calls and
migrations that backfill it. A field usually has a second writer in another app (a back office, a
password reset, an admin-wide update) that the first one does not hint at. The initial state is every
value a create path can write, which a DTO may let the caller choose, not the column default or a
Swagger example. A general update that accepts any value is drawn as such, not folded into a note. A row
that gets deleted, softly or physically, ends there: draw it. For each writer, read the guard and the
`WHERE` of its update, not only the value it sets: a guard that rejects one state lets every other state
through, and an update keyed on `result IS NULL` alone fires from any progress. A write that can repeat
on the same state is a loop. A creation that copies a row into a new one is an initial value of the new
row, not a transition of the old one. A list that shows a default when no row exists has a "no row"
state the reader will meet.

Imports that point at files not in the repo, and features the UI or docs mention that no code
implements, are worth writing down as you go: they become `unknowns` or `pitfalls`.

Constants are worth collecting. A fee rate, a hold timeout, a cancellation cutoff: these are what a
newcomer gets asked about, and they make good takeaways and quiz questions.

### Tracing a path

Every chart, flow and state transition is a path through the code, and the common mistake is to start
it where you first read, usually the service method. Whatever runs before that is then missing from the
picture, and so are the exits buried in helpers. Before drawing a path, write a short trace sheet:

1. **Entry.** The route registration with its method, the consumer, the scheduled job, or the CLI
   command. Note its decorators and the DTO or schema its body binds to.
2. **Before the handler.** From the request pipeline list: which guards, pipes, validation and
   middleware apply to this route, and what each returns on failure. Check global validation and the actual binding for each route with a body.
3. **The handler and every call it makes.** Follow each call that can throw, return early or write:
   `assert*` and `check*` helpers, loaders that throw not-found, lock and version checks, calls into
   other modules. List each `throw` with the status its error handler maps it to.
4. **Side effects.** Rows written, audit records, cache keys, events, outside calls, and which of them
   share the transaction. For a count based on an affected row or a return code, check the other
   causes of that same result, including constraints, ignored errors and missing input. Keep the
   observed signal distinct from the reason you think caused it.
5. **After.** Interceptors and serializers that change the answer, and what happens on rollback.

The sheet becomes `entry`, `via` and `exits` on the chart, and the boxes come from steps 3 and 4. Shared
layers that another chart already draws go into `via`, so the picture stays small and still complete.

## 3. Cryptic names

For a column or field whose name does not explain itself:

1. Find every place it is written and every place it is compared.
2. Look at the values: `'Y'`/`'N'`, single letters, small integers, constants.
3. Look at what happens next to it: what the code does when it has each value.
4. Record the verified behaviour and literal values with line references. Omit any expansion or intention that the code cannot support. A schema type or a write condition can be useful even when a business meaning is missing.

## 4. Reading for pitfalls

While reading, hold the code against what it claims. The usual finds:

- A check that looks like it applies and does not: a decorator on a class that the guard reads from the
  method, middleware that decodes a token without verifying it, a role test on one route and not its
  sibling.
- A rule enforced in one path only: validated on create but not on update, in the UI but not the API.
- Protection that expires: a lock or hold with a timeout and no durable check behind it.
- Retries and replays: a webhook or job delivered twice, or late.
- Failure nobody hears about: an exception that stops a chain of jobs, a result that is not checked.
- Words that disagree with the code: comments, help text, README commands, option descriptions.
- Things defined and never used, or used and never defined.

Each becomes a `pitfalls` item with the path and `checked`: `reproduced` or `read`. A newcomer needs the
three that matter, not thirty: rank them, and fold near-duplicates into one.

## 5. Trying the run instructions

A newcomer's first hour goes on getting the project to run, and READMEs rot. Try what is cheap: the
help command, the test suite, a dry run, a build, and for a command-line tool a real command on made-up
input, which is also how a pitfall gets reproduced. Record each command's `status` in `runbook.local`,
and when one fails, record why and the workaround, and add a pitfall.

Keep every effect inside a temporary copy:

- Work in a copy of the repo, so the user's tree stays untouched.
- Before running anything, find where the program writes by default (a file under the home directory, a
  default database path) and point it at the temporary directory with its environment variable or
  option. If it cannot be redirected, do not run it.
- A tool found on the machine is not proof the repo provides it: check that the binary comes from the
  copy's own install, or the result says nothing about a fresh checkout.
- Do not start long-running services, install system packages, send anything over the network beyond
  fetching dependencies, or run anything that needs credentials.

Omit commands you did not try. Record the exact command and a short, redacted outcome for each run. If you used a substitute command, give it a separate row.

## 6. Subagents for a large repo

One subagent per facet group, in parallel, each with a narrow brief. Give each:

- the repo path and which folders belong to it,
- the facet and the search patterns from the table above,
- the return format: Markdown lists of verified identities and facts with `path:line`, and reasons for exclusions,
- the instruction to report every item it finds, including ones that look minor.

Suggested split: data model; endpoints and flows through the back end; screens and navigation; auth,
roles and state changes; cross-cutting mechanisms; infra, run and deploy. The brief for flows asks for a
trace sheet per path (see "Tracing a path"), entry first, with every exit and its status. The mechanisms brief asks, for
each one, where a request enters it, its layers in order, what each layer returns on failure, and
where paths differ, such as a preview that answers 200 where a save answers 422. Ask each for the pitfalls it notices in its area. You
keep the purpose, takeaways, glossary and quiz: they need the whole picture.

Check what comes back. Open a few of the cited paths per subagent, and re-run the count yourself. Read
the code yourself for every fact that becomes a takeaway, a pitfall or a decision box, and for any fact
that two subagents state differently. The
build verifies that paths exist, not that they say what the fact claims.

## 7. Choosing what to mark as key

After the survey, answer these for yourself. The answers are the `takeaways`, the `key` sentences and
the `key: true` items.

- Which one entity does everything revolve around?
- Which component, if it stopped, would break the product?
- What happens without a user clicking anything?
- Which rule would a newcomer most likely break by accident?
- Where does money, personal data or an irreversible action pass through?
