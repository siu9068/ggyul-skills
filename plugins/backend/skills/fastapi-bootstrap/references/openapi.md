# Phase 8 · OpenAPI multi-doc + contract export

Three documents — Client / Admin / All — built from the **same route groups**
`create_app()` recorded when it mounted `CLIENT_ROUTERS` / `ADMIN_ROUTERS`. There is
no separate include list to keep in sync, which is the whole reason phase 6 stores
`app.state.route_groups`.

## app/openapi.py

```python
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from starlette.responses import HTMLResponse
from starlette.routing import BaseRoute


def build_schema(app: FastAPI, title: str, group: str | None) -> dict[str, Any]:
    """Build one OpenAPI document. group=None means every route."""
    groups: dict[str, list[BaseRoute]] = app.state.route_groups
    routes = app.routes if group is None else groups[group]
    return get_openapi(title=title, version="1.0.0", routes=routes)


def mount_docs(app: FastAPI) -> None:
    """Serve /docs/{client,admin,all} and their schemas. Call only in local-like stages."""

    def add(slug: str, title: str, group: str | None) -> None:
        schema_url = f"/openapi/{slug}.json"

        async def schema() -> dict[str, Any]:
            return build_schema(app, title, group)

        async def docs() -> HTMLResponse:
            return get_swagger_ui_html(
                openapi_url=schema_url,
                title=title,
                # Keeps a pasted Bearer token across page reloads — otherwise every
                # reload during a debugging session means re-authorising.
                swagger_ui_parameters={"persistAuthorization": True},
            )

        app.add_api_route(schema_url, schema, include_in_schema=False)
        app.add_api_route(f"/docs/{slug}", docs, include_in_schema=False)

    add("client", "API · Client", "client")
    add("admin", "API · Admin", "admin")
    add("all", "API · All", None)

    async def default_docs() -> HTMLResponse:
        return get_swagger_ui_html(openapi_url="/openapi/all.json", title="API · All")

    app.add_api_route("/docs", default_docs, include_in_schema=False)
```

`get_openapi(routes=...)` rebuilds the document on every call. That is fine at the
scale this runs (a developer hitting refresh) and it means a hot-reloaded route shows
up immediately — but do not call `build_schema` from inside a request handler that
serves real traffic.

The doc routes are added with `include_in_schema=False` and after the group
recording, so they never appear in any of the three documents.

## Authoring rules (enforced by fastapi-domain-module)

- A Korean, noun-form `summary` on **every** endpoint ("사용자 목록 조회"). That
  string is the sidebar entry a frontend developer scans; without it the sidebar is a
  list of paths. Use `description` only when the summary genuinely needs more.
- A Korean `description` on **every** schema field, plus `examples` when the format
  is not self-evident (dates, external ids, enum-like strings).
- The endpoint's **return annotation** is the response model. Adding
  `response_model=` as well duplicates it and silently wins if they disagree.
- `tags=[...]` per router, in Korean, naming the domain. No "Admin" prefix — the
  documents are already split by audience, so the prefix would be noise in both.
- Wire keys are camelCase via `CamelModel` (phase 9), so the document never
  describes a key shape the API does not actually emit.

One naming quirk worth expecting: a generic response like
`PaginatedResponse[ClientUserRes]` becomes the schema component
`PaginatedResponse_ClientUserRes_`. It is ugly in the generated TypeScript but
correct and stable; renaming it requires hand-written `openapi_extra`, which is not
worth the maintenance.

## Contract export (monorepo mode)

Python and TypeScript cannot share a type, so the contract flows one way: Pydantic
schemas → `openapi.json` → generated `.d.ts`. The Pydantic models remain the single
source of truth, and the frontend can never drift from them without regenerating.

`app/cli.py`:

```python
import json
import sys

from app.main import create_app
from app.openapi import build_schema


def export_openapi() -> None:
    """Print the full OpenAPI document to stdout."""
    # build_schema reads app.state.route_groups, which create_app() always populates —
    # so this works in any stage, including the ones where /docs is not mounted.
    app = create_app()
    json.dump(build_schema(app, "API", None), sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    export_openapi()
```

Register it in `pyproject.toml` so it is a command rather than a path to remember:

```toml
[project.scripts]
export-openapi = "app.cli:export_openapi"
```

Then generation is two steps, wired as a root `package.json` script:

```jsonc
{
  "scripts": {
    "codegen:api": "cd apps/api && uv run export-openapi > ../../packages/contracts/openapi.tmp.json && cd ../.. && pnpm dlx openapi-typescript packages/contracts/openapi.tmp.json -o packages/contracts/src/api.tmp.d.ts && mv packages/contracts/openapi.tmp.json packages/contracts/openapi.json && mv packages/contracts/src/api.tmp.d.ts packages/contracts/src/api.d.ts"
  }
}
```

Commit both the `openapi.json` and the generated `.d.ts`. Reviewers then see contract
changes as a diff in the pull request that caused them, instead of discovering them
when the frontend build breaks.

In standalone mode, stop after `export-openapi` — there is no frontend package to
generate into, and the JSON is still useful for client generation elsewhere.

## Gate

`mount_docs` reads `app.state.route_groups` (the same source `create_app()` mounted),
`/docs*` is only reachable behind the `is_local_like` guard, and — in monorepo mode —
the `export-openapi` script is registered. Phase 13 verifies that `/docs/admin`
actually shows only admin routes; that check is what proves the filtering works
rather than merely being wired.
