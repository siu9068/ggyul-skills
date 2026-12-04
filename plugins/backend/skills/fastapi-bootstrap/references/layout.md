# Phase 1 · Layout

Target: a uv-managed Python project. It lives either at the repo root
(**standalone**) or at `apps/api` inside an existing monorepo — decided in phase 0.
Everything below is relative to that api root.

Python dependencies are managed by **uv only**. Even in monorepo mode, do not add
the api to `pnpm-workspace.yaml` and do not give it a `package.json`: a pnpm
workspace member with no npm dependencies buys nothing and makes `pnpm install`
walk a directory it cannot resolve. The monorepo boundary here is the filesystem,
not the package manager.

## Package tree

```
<api root>/
├── pyproject.toml
├── uv.lock                      # phase 2
├── alembic.ini                  # phase 5
├── .env.example                 # phase 4
├── app/
│   ├── __init__.py
│   ├── main.py                  # phase 6 — create_app()
│   ├── router_groups.py         # phase 6 — CLIENT_ROUTERS / ADMIN_ROUTERS
│   ├── openapi.py               # phase 8
│   ├── health.py                # phase 7
│   ├── cli.py                   # phase 8 — export-openapi
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py            # phase 4
│   │   ├── stage.py             # phase 4
│   │   ├── logging.py           # phase 7
│   │   ├── errors.py            # phase 7
│   │   └── middleware.py        # phase 7
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base_class.py        # phase 5 — Base / CoreBase / SoftDeletableBase
│   │   ├── base.py              # phase 5 — model re-export for Alembic
│   │   ├── session.py           # phase 5
│   │   └── migrations/          # phase 5 — alembic env.py + versions/
│   ├── common/
│   │   ├── __init__.py
│   │   ├── schemas.py           # phase 9
│   │   └── pagination.py        # phase 9
│   └── domains/
│       └── __init__.py          # filled by fastapi-domain-module
└── tests/
    ├── conftest.py              # phase 11
    └── domains/
```

Every directory under `app/` needs an `__init__.py`. Implicit namespace packages
work at runtime but make mypy and Alembic's `prepend_sys_path` resolution
inconsistent between a local run and the container.

## pyproject.toml

```toml
[project]
name = "api"
version = "0.1.0"
requires-python = ">=3.15"   # PY from phase 0, the newest stable Python
dependencies = []          # phase 2 fills this

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["app"]

[dependency-groups]
dev = []                   # phase 2 fills this (PEP 735 — this is where `uv add --dev` writes)
```

`requires-python` is `PY` from phase 0, the newest stable Python on the day. Right after
writing the file, pin the same minor for local runs:

```bash
uv python pin 3.15        # writes .python-version; uv downloads the interpreter if it is missing
```

Without the pin, uv picks any interpreter that satisfies `requires-python`, so a machine
that later gets 3.16 would run a different minor than the image (infra.md). The code's own
syntax floor is 3.12: PEP 695 generics (`class PaginatedResponse[T]`) and `StrEnum` are
syntax errors on 3.11, so never lower `requires-python` below that.

The `[tool.hatch.build.targets.wheel]` line matters for the container. Without it,
hatchling cannot infer which directory is the package (the project is named `api`
but the package is `app`) and `uv sync` fails at the build step inside Docker, where
the failure is much more annoying to read than it is here.

## Monorepo extras

In monorepo mode, also create the destination for generated frontend types:

```
packages/contracts/
├── package.json      # { "name": "@app/contracts", "types": "src/api.d.ts" }
└── src/              # generated in phase 8 — do not hand-edit
```

Unlike the NestJS convention, this package is **generated, not authored**: Python
and TypeScript cannot share a type, so the OpenAPI schema is the contract and the
types flow one way (Pydantic → openapi.json → .d.ts). Phase 8 wires the generator.

## Gate

`pyproject.toml` parses, the `app/` tree exists with `__init__.py` files, and — in
monorepo mode — `packages/contracts/` exists.

## Idempotency

If the tree already exists, only add what is missing. Never rewrite an existing
`pyproject.toml` wholesale; merge the needed tables so a project that already
declares scripts or extra tooling keeps them.
