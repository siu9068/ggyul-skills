# Phase 3 · Tooling (ruff + mypy + pytest)

All three tools configure from `pyproject.toml`, so there are no extra dotfiles to
drift. Append these tables to the file written in phase 1.

```toml
[tool.ruff]
target-version = "py<PY_DIGITS>"   # PY from phase 0
line-length = 100
# ["."] so the top-level `app` / `tests` packages resolve as first-party. ["app",
# "tests"] makes isort look *inside* them, so `app.*` is classified third-party and
# sorted into the same block as sqlalchemy — a lint error in every module.
src = ["."]

[tool.ruff.lint]
select = [
  "E", "W",   # pycodestyle
  "F",        # pyflakes
  "I",        # isort — import ordering, so nobody argues about it in review
  "UP",       # pyupgrade — keeps syntax at the target-version floor
  "B",        # bugbear
  "ASYNC",    # blocking calls inside async def — the bug this stack is most prone to
  "RUF",
]
ignore = ["B008"]  # FastAPI's Depends()/Query() in defaults is the documented idiom

[tool.ruff.lint.per-file-ignores]
"app/db/migrations/versions/*" = ["E501"]  # generated DDL lines are long and fine
# conftest.py sets env vars before importing the app on purpose (testing.md).
# Configure the exemption here rather than with inline `# noqa: E402` comments:
# ruff does not always raise E402 for that preamble, and an unused noqa then trips
# RUF100 — which the `RUF` selector above turns into an error.
"tests/conftest.py" = ["E402"]

[tool.mypy]
python_version = "<PY>"    # PY from phase 0
strict = true
plugins = ["pydantic.mypy"]
exclude = ["app/db/migrations/versions/"]  # generated, and Alembic's globals confuse it

[[tool.mypy.overrides]]
module = ["asyncpg.*"]
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "session"
asyncio_default_test_loop_scope = "session"
```

## Why these specific settings

**`ASYNC` rules.** In an async service the most expensive mistake is a synchronous
call inside `async def` — `requests.get`, `time.sleep`, a blocking file read. It
blocks the event loop for every concurrent request, and the symptom is "the whole
service got slow" rather than "this endpoint is slow", which is much harder to trace
back. A linter catches it for free.

**`ignore = ["B008"]`.** bugbear flags function calls in default arguments because
they evaluate once at definition time. That is exactly what FastAPI's
`Depends()`/`Query()` are designed to do, so the rule fires on every correct
endpoint in the project. Ignoring it project-wide is right; the alternative is a
`noqa` on every route.

**`strict = true` with the pydantic plugin.** Strict mode is what makes the
`Mapped[...]` annotations and response-model return types actually load-bearing
rather than decorative. The plugin teaches mypy about Pydantic's generated
`__init__`, so `Settings()` and schema constructors type-check against their fields
instead of accepting anything.

**Both pytest-asyncio loop scopes set to `session`.** These two settings must agree.
Phase 11 creates the database engine in a session-scoped fixture; if fixtures run on
a session loop while tests run on per-function loops, the asyncpg connections are
bound to a loop that is already closed by the time a test uses them, and the failure
reads as a confusing `RuntimeError: Event loop is closed` or
`attached to a different loop` rather than as a configuration problem. Setting only
one of the two is the common half-fix.

## Gate

The three tables exist in `pyproject.toml`.

Do **not** run `mypy`, `ruff check`, or `pytest` here. `app/` still has no modules,
so mypy has nothing to check, and pytest exits with code 5 (no tests collected) —
neither result tells you anything, and treating exit 5 as a failure stalls the
scaffold on a non-problem. The real gate is phase 13, after `create_app()` and the
modules it references all exist.

## Idempotency

If any of these tables already exist, leave the project's own choices alone and only
add missing keys. A team that already picked a different `line-length` does not need
this convention to overrule it.
