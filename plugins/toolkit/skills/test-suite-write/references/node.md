# Node and TypeScript

Runner: what the project has. Otherwise vitest. NestJS ships jest, so keep it there. A project
with no dependencies uses `node --test` and gains none.

Apply the actual file or project filter for the selected level to every example.

| Runner | Result file | Coverage |
|---|---|---|
| vitest | `vitest run --reporter=default --reporter=junit --outputFile.junit=<dir>/runs/<name>.xml` | `--coverage` with @vitest/coverage-v8 |
| jest | `jest --reporters=default --reporters=jest-junit` with `JEST_JUNIT_OUTPUT_FILE` (dev dependency jest-junit) | `--coverage` |
| node:test | `node --test --test-reporter=spec --test-reporter-destination=stdout --test-reporter=junit --test-reporter-destination=<file> "test/<level>/*.test.js"` | `--experimental-test-coverage` |
| playwright | `playwright test --reporter=list,junit` with `PLAYWRIGHT_JUNIT_OUTPUT_NAME` | not applicable |

- node:test takes files or a quoted glob, never a directory. Naming one reporter silences the
  console, so name both as in the table. All of these runners continue past a failure by default.
- Layout: follow the project. Otherwise `*.test.ts` beside the source for unit, `test/integration`,
  `test/acceptance`, `test/e2e` for tests that start the server or the binary, and `e2e/` for
  playwright. In a workspace, tests live in the package they test and
  each package has its own commands.
- HTTP in process: supertest on the server instance, `app.inject` for Fastify, `app.request` for
  Hono. NestJS: `Test.createTestingModule({imports: [AppModule]})`, override only the providers
  that reach outside the process, and apply the same pipes, filters and guards as `main.ts`, or the
  test checks an app that does not exist.
- Next.js and React: component and hook tests with Testing Library in vitest or jest with jsdom.
  Route handlers and server actions can be called directly for their logic, but that skips
  middleware and routing, so use the started app when testing the real route at a selected level. Pages and navigation
  are playwright e2e, with `webServer` in `playwright.config.ts` starting the app.
- Database: testcontainers, or the project's docker compose test service. Prisma: a schema per
  worker. TypeORM: `synchronize` or migrations against the test database, truncate between tests.
- Third party HTTP: msw or nock. Time: `vi.useFakeTimers()` or `jest.useFakeTimers()` with
  `setSystemTime`.
- Playwright: select by role and label, never by generated class names. One logged in
  `storageState` per role, created in a setup project.
- `test_name` form: the `it`/`test` title, exactly as written in the file. Some runners join the
  `describe` titles before it and some nest them, and the match handles both. Keep ` > ` and `::`
  out of titles, because test names are split on them.
