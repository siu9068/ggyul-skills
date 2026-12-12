# Phase 11 · Test setup

The pytest configuration was written in phase 3. This phase writes `tests/conftest.py`,
which carries three fixtures: the engine, a transaction-per-test session, and an
httpx client wired to the app.

## tests/conftest.py

```python
import os

# This block must run BEFORE anything imports app.core.config, which instantiates
# Settings at import time (settings.md). pytest imports conftest.py before it imports
# any test module, so this is the one place the test environment can be established —
# which is why every app import below sits under this block rather than at the top.
os.environ.setdefault("STAGE", "local")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ["DB_NAME"] = "app_test"  # never inherit a development DB_NAME

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_session
from app.main import create_app


@pytest.fixture(scope="session")
async def engine() -> AsyncIterator[AsyncEngine]:
    if settings.db_name != "app_test" or settings.db_host not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Refusing to reset a database outside the local test instance")
    eng = create_async_engine(settings.database_url)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """One outer transaction per test, rolled back at the end.

    Tests share a schema without sharing data, and nothing needs truncating between
    them — the rollback is the cleanup. Binding the session to an explicit connection
    (rather than to the engine) is what keeps the test's writes inside that outer
    transaction, so even a service that commits stays contained.
    """
    conn: AsyncConnection
    async with engine.connect() as conn:
        trans = await conn.begin()
        maker = async_sessionmaker(bind=conn, expire_on_commit=False)
        async with maker() as s:
            yield s
        await trans.rollback()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
```

These imports sit below the env block deliberately. Do not tag them with inline
`# noqa: E402` — ruff does not reliably raise E402 for this preamble, and the unused
directive then trips `RUF100`, which `tooling.md` selects as an error. The exemption
belongs in `[tool.ruff.lint.per-file-ignores]` instead, where it is correct either way.

## The four things that break here, and why

**`AsyncClient(app=app)` no longer exists.** httpx removed the shortcut in 0.28; the
app now goes through `ASGITransport(app=app)`. Most FastAPI testing material predates
this and produces a `TypeError` about an unexpected keyword.

**`raise_app_exceptions=False`.** Starlette's `ServerErrorMiddleware` sends the 500
response and then re-raises so the server logs the traceback (observability.md). With
the default `True`, a test asserting `response.status_code == 500` receives the
exception instead of the response, and the catch-all handler looks broken when it is
working exactly as designed.

**`ASGITransport` does not run the lifespan.** Startup and shutdown never fire, so
anything created there is `None` during tests. In this convention the engine is
module-level, so nothing breaks — but the moment something real moves into `lifespan`,
wrap the app in `asgi_lifespan.LifespanManager` after adding `asgi-lifespan` to the dev group instead of
discovering it as an `AttributeError` inside a request.

**Both loop scopes must be `session`.** Phase 3 set
`asyncio_default_fixture_loop_scope` and `asyncio_default_test_loop_scope` to
`session` together. The engine fixture is session-scoped, so its asyncpg connections
belong to the loop that created it; if tests then run on per-function loops, those
connections are used from a loop they are not attached to and fail with
`Event loop is closed` or `Task got Future attached to a different loop` — errors
that read like a driver bug rather than a configuration mismatch.

## Schema creation vs migrations

The engine fixture uses `Base.metadata.create_all`, which is fast and exactly matches
the models. It does **not** exercise the Alembic migration chain, so a migration that
diverges from the models still passes the whole suite. Close that gap in CI with one
extra job that runs `uv run alembic upgrade head` against an empty database — cheap,
and it catches the class of bug where the models are right and the migration is not.

## Test database

Reserve `app_test` exclusively for tests. Before running pytest, verify that this is a
dedicated local instance distinct from the application DB, including any forwarded port.
If the app uses `app_test`, choose a separate test DB in both guards first. Create it once:

```bash
docker compose exec db createdb -U postgres app_test   # run from the repo root
```

## Gate

`tests/conftest.py` exists with the three fixtures, and `uv run pytest` runs and
reports no tests collected. Exit code 5 (no tests) is the expected result here, not a
failure — the first real test arrives with the first domain in phase 12.
