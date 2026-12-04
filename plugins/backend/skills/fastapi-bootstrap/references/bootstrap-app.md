# Phase 6 · App bootstrap

Two files: `app/router_groups.py` (the shared registration arrays) and `app/main.py`
(`create_app()` + lifespan). This phase forward-references files written in phases
7–9; that is expected, and it is why the compile gate lives in phase 13.

## app/router_groups.py

```python
from fastapi import APIRouter

# The single registration surface. create_app() mounts these, and app/openapi.py
# builds the per-audience documents from the very same lists — so a router that is
# mounted is documented, and a documented route is mounted. There is no second place
# to forget. fastapi-domain-module appends here.
CLIENT_ROUTERS: list[APIRouter] = []
ADMIN_ROUTERS: list[APIRouter] = []
```

## app/main.py

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.routing import BaseRoute

from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestIdMiddleware
from app.core.stage import is_local_like
from app.db.session import engine
from app.health import router as health_router
from app.openapi import mount_docs
from app.router_groups import ADMIN_ROUTERS, CLIENT_ROUTERS


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    # Dispose on shutdown so in-flight connections close cleanly instead of being
    # dropped when the process exits — otherwise every rolling deploy leaves the
    # database holding sockets until its own idle timeout reaps them.
    await engine.dispose()


def create_app() -> FastAPI:
    configure_logging(settings.stage)

    app = FastAPI(
        title="API",
        version="1.0.0",
        lifespan=lifespan,
        # The built-in docs are off here and re-mounted below, behind the stage
        # guard. Leaving them on would publish a complete, unfiltered schema of every
        # admin route in production — the one place this convention must not leak.
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    # Starlette wraps middleware in reverse registration order: the LAST one added is
    # the OUTERMOST. CORS goes last so it still answers a preflight request that an
    # inner layer would have rejected, and so its headers survive on error responses.
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health_router, prefix="/api")

    # Mount the shared arrays and record which routes each audience contributed, so
    # app/openapi.py can filter the documents without a second source of truth.
    # Stored on app.state rather than a module global: create_app() is called again
    # in every test, and a module-level list would accumulate across calls.
    groups: dict[str, list[BaseRoute]] = {"client": [], "admin": []}
    for name, routers in (("client", CLIENT_ROUTERS), ("admin", ADMIN_ROUTERS)):
        for router in routers:
            before = len(app.routes)
            app.include_router(router, prefix=settings.api_prefix)
            groups[name].extend(app.routes[before:])
    app.state.route_groups = groups

    if is_local_like(settings.stage):
        mount_docs(app)

    @app.get("/ping", include_in_schema=False)
    async def ping() -> str:
        """Liveness only — no dependencies, so it answers even when the DB is down."""
        return "pong"

    return app


app = create_app()
```

## The order, and why it is this order

1. **`configure_logging` first.** Anything that logs during construction — a
   deprecation warning, a driver notice — should already land in the configured
   format. Configure it after and the first few lines of every boot are unstructured.
2. **`FastAPI(...)` with docs disabled.** Disabling here rather than deleting routes
   later means there is never a window in which the schema is reachable.
3. **Middleware.** Reverse-order wrapping is the part people get backwards; the
   comment in the code is there because the failure (missing CORS headers on 500s,
   missing request-id in logs) never points at ordering.
4. **Exception handlers.** Registered before routers purely for readability — they
   apply app-wide regardless — but keeping them adjacent to middleware groups all the
   cross-cutting concerns in one block.
5. **Health, then domain routers.** Health mounts at `/api/health`, outside the
   versioned prefix: a readiness probe should not have to be updated when the API
   version changes.
6. **Docs last**, behind `is_local_like`, because they read the route groups the
   previous step just built.

## `create_app()` as a factory, not a module-level app

The module still exposes `app = create_app()` for `uvicorn app.main:app`, but the
factory is what tests use — each test gets an app whose dependencies can be
overridden without leaking into the next one. Building the app inline at module level
instead makes `app.dependency_overrides` global state shared by the whole test
session, and the resulting failures are order-dependent.

## Gate

`app/main.py` and `app/router_groups.py` exist; `create_app()` reads
`CLIENT_ROUTERS`/`ADMIN_ROUTERS` and stores `app.state.route_groups`; the built-in
`docs_url`/`redoc_url`/`openapi_url` are all `None`. Do not boot yet — phase 7's
`app.core.errors` and phase 8's `app.openapi` do not exist until those phases run.
