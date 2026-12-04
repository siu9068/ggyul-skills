# Phase 5 · Persistence (SQLAlchemy 2.0 async + Alembic)

Four files and one config: the declarative bases, the model re-export module, the
engine/session wiring, and Alembic's async `env.py`.

## app/db/base_class.py

```python
from datetime import datetime

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Attached BEFORE any model is defined. Without it, PostgreSQL names constraints and
# indexes itself, Alembic autogenerate cannot match a generated name to a metadata
# object, and it emits drop+create churn for constraints nothing touched. Adding this
# later is worse than never adding it: every existing constraint then has the "wrong"
# name and the next autogenerate tries to rename all of them at once.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CoreBase(Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class SoftDeletableBase(CoreBase):
    __abstract__ = True

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None, index=True
    )
```

Timestamps are `timezone=True` throughout. A naive `TIMESTAMP` column silently
reinterprets its value when the server, the container, and the developer's laptop
disagree about the timezone, and the corruption is invisible until someone compares
two rows written from different machines.

`deleted_at` is indexed because every client-facing query filters on it (see
fastapi-domain-module); an unindexed nullable column here means a sequential scan on
every list endpoint.

## app/db/base.py — the module Alembic actually sees

```python
"""Single import surface for Alembic's target_metadata.

Every model MUST be imported here. Alembic's env.py imports only this module, so a
model that is missing is absent from Base.metadata — and autogenerate reads "table
present in the database, absent from metadata" as "this table was deleted" and emits
a drop_table for it. A forgotten import here is the one mistake in this stack that
generates a data-loss migration that looks entirely plausible.
"""

from app.db.base_class import Base, CoreBase, SoftDeletableBase

# from app.domains.user.models import User  # noqa: F401  ← added by fastapi-domain-module

__all__ = ["Base", "CoreBase", "SoftDeletableBase"]
```

## app/db/session.py

```python
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.stage import Stage

engine = create_async_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    pool_pre_ping=True,   # a connection killed by a proxy or idle timeout is replaced, not raised
    echo=settings.stage is Stage.LOCAL,
)

# expire_on_commit=False is not a micro-optimisation. The default expires every
# attribute after commit, so the next attribute access issues a lazy refresh — and a
# lazy refresh from async code raises MissingGreenlet, at response-serialization time,
# far away from the commit that caused it.
SessionFactory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_session() -> AsyncGenerator[AsyncSession]:
    """Request-scoped session: commit on success, roll back on any exception."""
    async with SessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

One session per request, committed by the dependency rather than by each service.
Services stay composable — two of them can participate in one request's transaction
without either knowing about the other.

## alembic.ini

```ini
[alembic]
script_location = app/db/migrations
prepend_sys_path = .
path_separator = os
# sqlalchemy.url is deliberately empty — env.py sets it from Settings so there is
# exactly one place the database URL is defined.
sqlalchemy.url =
file_template = %%(year)d%%(month).2d%%(day).2d_%%(hour).2d%%(minute).2d_%%(slug)s

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARNING
handlers = console

[logger_sqlalchemy]
level = WARNING
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
```

The timestamped `file_template` makes `versions/` sort chronologically. The default
template leads with the random revision hash, so the directory listing tells you
nothing about order — which matters the first time you need to read a migration
history during an incident.

## app/db/migrations/env.py

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection, pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import settings
from app.db.base import Base  # imports every model — see base.py

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)
if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,            # otherwise a String(50)→String(255) change is not detected
        compare_server_default=True,  # otherwise a changed default is silently skipped
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_async_migrations())
```

Alembic's generated `env.py` is synchronous. Running it unchanged against an
`asyncpg` URL fails immediately, so this async version replaces it wholesale rather
than being patched into it.

`app/db/migrations/script.py.mako` is also required — `alembic revision` needs it and
will not create it for you — but do **not** ship Alembic's default copy unchanged. It
emits `from typing import Sequence, Union` and `Union[str, Sequence[str], None]`,
which the `UP` (pyupgrade) rules in tooling.md flag. Since the template is what every
future revision is rendered from, an unmodernised copy regenerates the same lint
errors on every migration forever. Convert it once when you write it:

```python
"""${message}

Revision ID: ${up_revision}
% if down_revision:
Revises: ${down_revision | comma,n}
% else:
Revises:
% endif
Create Date: ${create_date}

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
% if imports:
${imports}
% endif

# revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: str | Sequence[str] | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    """Upgrade schema."""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Downgrade schema."""
    ${downgrades if downgrades else "pass"}
```

The two `% if` blocks are there for ruff: the default template leaves a trailing space
after `Revises:` on the first revision (W291) and a blank line where `${imports}` is empty
(I001). Measured 2026-12-01 on ruff 0.17.6.

Verify by generating one throwaway revision, running `uv run ruff check`, then
deleting it. An empty revision still reports F401 twice, for `sa` and `op`: nothing uses
them until a real migration does, so those two are expected and anything else is a finding.

## Gate

- `Base.metadata` carries the naming convention, and no model is defined before it.
- `app/db/base.py` exists and `env.py` imports `target_metadata` from it.
- `env.py` sets `compare_type=True` and `compare_server_default=True`.
- `uv run alembic current` connects (with the database up) — proving `env.py`,
  settings, and the driver all agree before any migration exists.

## Idempotency

If `app/db/migrations/versions/` already contains revisions, do not touch them and do
not re-run `alembic init`. Add only the missing files.
