# Phase 14 · Agent rules (AGENTS.md)

Phases 1 to 12 put the convention into code only. This phase writes it down at the repo
root, so every agent session in the project starts from the rules, and `convention-audit`
has a file to check the code against. The section holds rules, not explanations: the
reasons stay in this skill's references.

## Where

- `AGENTS.md` at the **repo root** in both layouts, one section between the two marker
  lines below. A sibling bootstrap adds its own section to the same file.
- `CLAUDE.md` at the repo root makes Claude Code load it. If there is none, write one
  holding the single line `@AGENTS.md`. If one exists and does not mention `AGENTS.md`,
  append that line and leave the rest alone.

If `AGENTS.md` exists, keep everything outside the markers. No markers yet: append the
section at the end. Markers present: replace only what is between them, and mark the phase
`skipped` when the text already matches.

## The section

Copy it verbatim and change one line: `Scope` is `apps/api/` in the monorepo and
`the repo root` standalone. The rule sentences start with Always or Never on purpose:
`convention-audit` extracts rules by those words and by the code blocks under them.

````markdown
<!-- fastapi-api:start -->
## API conventions (FastAPI, SQLAlchemy 2.0 async + Alembic)

Scope: `apps/api/`. Paths below are relative to it. For new domains, use the repo’s `api-creator` if installed. Otherwise use `fastapi-domain-module` for scaffolding. Follow `fastapi-migration` for schema changes.

### Verify before calling a change done

```bash
uv run ruff check
uv run mypy app
uv run pytest          # needs `docker compose up -d db` and the `app_test` database
```

Never add black, isort, flake8 or a ruff, mypy or pytest config file: `pyproject.toml`
holds all three. Always add a package with `uv add` or `uv add --dev`, without a version.

### Layers: one domain is `app/domains/<domain>/`

| File | Owns | Never contains |
|------|------|----------------|
| `models.py` | the SQLAlchemy table model | Pydantic validators |
| `admin_schemas.py`, `client_schemas.py` | that interface's request and response schemas | in the client file, internal fields such as `deleted_at` |
| `admin_router.py`, `client_router.py` | endpoints with their `prefix`, `tags` and `summary` | the API version, code that builds the list envelope |
| `admin_service.py`, `client_service.py` | plain async functions that take the session and return schemas | a class, an `is_admin` branch |
| `service.py`, optional | non-trivial logic both services share | a one-line `select()` both happen to use |

### Routers

Always declare the response with the return annotation. Never pass `response_model=`.

```python
# Never
@router.get("", response_model=PaginatedResponse[ClientUserRes])
# Always
async def list_users(...) -> PaginatedResponse[ClientUserRes]:
```

- Always give every endpoint a Korean, noun-form `summary` and every domain router Korean
  `tags=[...]` that name the domain. Never prefix a tag with "Admin".
- Always write the prefix without the version: `prefix="/user"`, `prefix="/admin/user"`.
  Never put `/api/v1` in a `prefix` or a route path of a domain file.
- Always register a router in `app/router_groups.py`, in `CLIENT_ROUTERS` or
  `ADMIN_ROUTERS`, sorted by domain name. Never list a router anywhere else.
- Always return `PaginatedResponse[<ItemSchema>]` from a list endpoint, built in the
  service with `PageMeta`. Never subclass `PaginatedResponse`.

### Services, sessions, transactions

- Always write services as plain async functions taking the `AsyncSession`. Never a class.
- Never call `session.commit()` in a service: `get_session` commits once per request and
  rolls back on any exception.
- Always filter `<Model>.deleted_at.is_(None)` in every client query. Only an admin
  service may return soft-deleted rows.
- Always load a relationship that a response schema includes: `selectinload(User.posts)`.

### Errors and logging

- Always raise `AppError(code, message, status_code)` from `app.core.errors` for a domain
  failure. Never raise `HTTPException` for one.
- Never return an error body other than `{"code", "message", "detail"}`, and never echo
  `str(exc)` to the client.
- Always log with `structlog.get_logger()`. Never pass the request id through arguments.

### Schemas and models

- Always inherit `CamelModel` in every request and response schema, never `BaseModel`.
- Always set `ConfigDict(from_attributes=True)` on a response schema and a Korean
  `description` on every schema field.
- Always inherit `SoftDeletableBase` or `CoreBase` from `app.db.base_class` in a model,
  annotate every column with `Mapped[...]` and give it a Korean `comment=`.
- Always import a new model in `app/db/base.py`.
- On a soft-deletable model, always make a unique column a partial unique index with
  `postgresql_where=text("deleted_at IS NULL")`. Never `unique=True`.

### Settings and env

Always make every variable the app reads a field on `Settings` in `app/core/config.py`.
Never read `os.environ` anywhere else, except the test defaults in `tests/conftest.py`.

```python
# Never
os.environ["DB_HOST"]
# Always
settings.db_host
```

- Always keep one `.env`, at the repo root, uncommitted. Never commit or invent a secret.
- Never name a variable bare `PORT`, `HOST`, `SECRET` or `DEBUG`: the port is `API_PORT`.
- Always add a new variable to `Settings` and to the repo-root `.env.example` together.

### Database and migrations

- Always change the schema with a revision from
  `uv run alembic revision --autogenerate -m "<verb_subject>"`, generated against a
  reachable database at head. Never hand-write a revision when the database is down.
- Always read `upgrade()` before a revision counts as safe. On `drop_column`,
  `drop_table`, a narrowed type or `nullable=False` on a populated table, stop and ask.
  When a drop is unintended, never delete the line by hand: fix the cause, delete the
  revision and regenerate.
- Always turn a rename that arrives as `drop_column` plus `add_column` into
  `op.alter_column(..., new_column_name=...)`.
- Never apply migrations when the app starts. Never call `Base.metadata.create_all()`
  outside `tests/conftest.py`.

### Tests

- Always use the `session` and `client` fixtures from `tests/conftest.py`: each test runs
  in one transaction that is rolled back.
- Always put a domain's tests in `tests/domains/<domain>/`.
<!-- fastapi-api:end -->
````

Every rule above restates a decision made in another reference of this skill, in
`fastapi-domain-module` or in `fastapi-migration`; when one of those changes, change the
line here too.

## Gate

From the repo root: `grep -c 'fastapi-api:start' AGENTS.md` and `grep -c 'fastapi-api:end'
AGENTS.md` both print 1, the `Scope` line names the layout's api root, text that was in
`AGENTS.md` before is still there, and `grep -c '@AGENTS.md' CLAUDE.md` prints 1 or more.
