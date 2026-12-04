# Phase 4 · Settings / env

Fail fast: validate the whole environment once at import time, give it types, and
keep the stage strings in one enum so no magic string spreads.

## One env file, at the repo root

There is exactly **one** `.env`, and it sits at the **repo root** in both layouts —
never `apps/api/.env`. Standalone the repo root already is the api root; monorepo mode
is the change. `apps/api`, `apps/web`, and `docker-compose.yml` all need the same
`DB_*` and the same ports, and two files holding the same numbers drift into "it builds
but it won't connect", which is slow to find because nothing errors. Compose also
interpolates `${VAR}` only from a `.env` next to itself (infra.md), so a root file has
to exist regardless.

Two consequences, both load-bearing:

- **No bare framework names.** Every var here is visible to every app that
  `env_file:`s it. `PORT` is the one that bites — Next.js reads it, so an api
  `PORT=9999` silently moves the web container off 3000 and the only symptom is
  `localhost:3000` not answering. Use `API_PORT`, `WEB_PORT`, `DB_PORT_HOST`; never
  `PORT`, `HOST`, `SECRET`, or `DEBUG` bare.
- **`extra="forbid"` cannot survive a shared file.** See below — this is the one that
  turns a correct root `.env` into a refused startup.

## app/core/stage.py

```python
from enum import StrEnum


class Stage(StrEnum):
    LOCAL = "local"
    DOCKER = "docker"
    PROD = "prod"


def is_local_like(stage: Stage) -> bool:
    """Local and docker are developer environments: docs are served, SQL is echoed."""
    return stage in (Stage.LOCAL, Stage.DOCKER)
```

`is_local_like` is reused by `create_app()` (the OpenAPI docs guard, phase 8), the
engine's `echo` flag (phase 5), and the log renderer choice (phase 7). One helper
means "is this a dev environment" is answered the same way everywhere — adding a
`staging` stage later is a one-line change instead of a grep.

## app/core/config.py

```python
from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.stage import Stage


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # monorepo: the repo-root .env, two levels above apps/api. standalone: ".env"
        env_file="../../.env",
        env_file_encoding="utf-8",
        # "ignore", not "forbid": the root .env is shared with apps/web, so it carries
        # WEB_PORT and NEXT_PUBLIC_* that are not fields here. See the note below.
        extra="ignore",
    )

    stage: Stage
    api_port: int = 9999
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = []

    db_host: str
    db_port: int = 5432
    db_user: str
    db_password: str
    db_name: str
    db_pool_size: int = 10

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url(self) -> str:
        # asyncpg, not psycopg2 — see dependencies.md. quote_plus so a password
        # containing '@' or '/' does not silently corrupt the host part.
        return (
            f"postgresql+asyncpg://{self.db_user}:{quote_plus(self.db_password)}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Instantiated at import time on purpose: a missing or malformed variable must kill
# the process during startup, not at 3am on the first request that happens to touch
# it. Pydantic reports every problem in one ValidationError, so one restart tells the
# operator everything that is wrong rather than one variable per restart.
settings = get_settings()
```

**`extra` is the single-file tax.** `extra="forbid"` makes a typo in `.env` an error
instead of a silent default: write `DB_HSOT=...` and it refuses to start and names the
key, where `"ignore"` boots happily against `localhost`. That is genuinely worth
having — and it is incompatible with a shared file. Under `forbid`, `apps/web`'s
`WEB_PORT` in the root `.env` is an unrecognized key, and the api will not start at
all. Since pydantic-settings also reads the real process environment, `forbid` is
already fragile in a container (`PATH`, `HOSTNAME`, … are filtered, but anything you
inject is not).

So take `"ignore"` and buy the typo check back where it costs nothing — the gate below
compares `Settings` fields against `.env.example` keys, which catches the `DB_HSOT`
case at bootstrap time rather than at boot. If you would rather keep `forbid`, the
price is a per-app `.env`, and then the ports and `DB_*` are duplicated again; that
trade is only worth making when api and web actually deploy from different secret
stores.

`env_file` is resolved relative to **cwd**, not to this module, so `../../.env` assumes
the api is run from `apps/api` (which `uv run` inside that dir does). If a runner uses
a different cwd, make it absolute:
`env_file=Path(__file__).resolve().parents[2] / ".env"`.

`api_port` reads `API_PORT` — not `PORT`, per the naming rule above. Anything that
starts uvicorn (`infra.md`) reads the same variable, so the port lives in one place.

Field names are lowercase because pydantic-settings matches environment variables
case-insensitively: `db_host` reads `DB_HOST`. Keep the Python side snake_case and
the `.env` side SCREAMING_CASE; do not add an `env=` alias to force one or the other.

## `<repo root>/.env.example` (committed) — the real `.env` is not

```dotenv
STAGE=local
API_PORT=9999
API_PREFIX=/api/v1
CORS_ORIGINS=["http://localhost:3000"]

DB_HOST=localhost
DB_PORT=5432
DB_PORT_HOST=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=app
DB_POOL_SIZE=10
```

`DB_PORT` is what host processes dial (`uv run uvicorn`, alembic, pytest, all with
`DB_HOST=localhost`); `DB_PORT_HOST` is where compose publishes postgres (infra.md). Keep
them equal, and change both when 5432 is already taken on the host. The api container
does not read either: compose overrides `DB_HOST` to `db` and `DB_PORT` to `5432`, the
port postgres listens on inside the network. Measured 2026-12-01 with `DB_PORT_HOST=5495`:
with only that key changed, the host app dialed `localhost:5432`; with both changed and no
compose override, the container dialed `db:5495`. `DB_PORT_HOST` has
no `Settings` field, which is fine under `extra="ignore"`; it is compose's, not the
app's.

In a monorepo the frontend bootstrap **appends** its `WEB_PORT` / `NEXT_PUBLIC_*`
block to this same file rather than writing its own. Ensure the root `.gitignore` has
`.env*` with a `!.env.example` negation under it, and verify with
`git check-ignore -q .env.example` (exit 1 = correctly not ignored).

`CORS_ORIGINS` is JSON because pydantic-settings parses complex types (`list`,
`dict`) as JSON from the environment. A bare comma-separated string raises a
`SettingsError` at startup, which is a confusing first experience for anyone copying
this file — hence the brackets and quotes in the example.

## Rules

- Every variable the app reads is a field on `Settings`. Reading `os.environ`
  directly anywhere else re-introduces the untyped, unvalidated access this phase
  exists to remove.
- `.env` is for local and docker only. Production secrets are injected at runtime as
  environment variables (or from a secret manager) — never committed, never baked
  into the image.
- Do not invent secret values. `.env.example` documents the shape; the real `.env`
  stays uncommitted and the user fills it.
- One env file per repo. If you find yourself writing `apps/api/.env`, the reason is
  usually "the relative path was annoying" — fix the path, not the count.

## Gate

`app/core/config.py`, `app/core/stage.py`, and a **repo-root** `.env.example` exist;
no `apps/api/.env*` does. Every field on `Settings` without a default appears in
`.env.example`, **and every `.env.example` key that is not compose-only
(`DB_PORT_HOST`, `WEB_PORT`, `NEXT_PUBLIC_*`) is a `Settings` field.** Both directions
matter now: the first catches a required field missing from the example (a guaranteed
failed first boot on a fresh clone), the second is what replaces the typo detection
`extra="forbid"` used to give — with `"ignore"`, a misspelled key is otherwise silent.

Also check no key in the example is a bare framework name (`PORT`, `HOST`, `SECRET`,
`DEBUG`), and that `uv run python -c "from app.core.config import settings"` succeeds
from the api dir — that is the one command that proves the `env_file` path resolves.
