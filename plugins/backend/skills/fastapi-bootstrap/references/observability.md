# Phase 7 · Observability

Three concerns: every error leaves through one envelope, every log line carries the
request it belongs to, and `/api/health` tells the truth about the database.

## app/core/errors.py

```python
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = structlog.get_logger()


class AppError(Exception):
    """Domain failure with a machine-readable code the frontend can branch on.

    Raising HTTPException everywhere gives the client only a status and a Korean
    sentence, which forces it to string-match error messages. A stable `code` is the
    part a frontend can actually write logic against.
    """

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _envelope(code: str, message: str, detail: Any = None) -> dict[str, Any]:
    return {"code": code, "message": message, "detail": detail}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code, content=_envelope(exc.code, exc.message)
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(f"HTTP_{exc.status_code}", str(exc.detail)),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # jsonable_encoder is required, not decorative: exc.errors() can contain the
        # original ValueError instance under "ctx", which the JSON encoder refuses to serialize.
        # Without it, a bad request turns into a 500 from the error handler itself.
        return JSONResponse(
            status_code=422,
            content=_envelope(
                "VALIDATION_ERROR", "요청 값이 올바르지 않습니다.", jsonable_encoder(exc.errors())
            ),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        await log.aexception("unhandled_error", path=request.url.path, method=request.method)
        # Never echo str(exc) to the client: tracebacks and driver errors leak table
        # names, queries, and occasionally connection strings.
        return JSONResponse(
            status_code=500, content=_envelope("INTERNAL_ERROR", "서버 오류가 발생했습니다.")
        )
```

Catching `StarletteHTTPException` rather than FastAPI's `HTTPException` is
deliberate — the latter is a subclass, and Starlette raises the base class itself for
404s and 405s it generates before routing. Registering only the subclass leaves those
responses in Starlette's default shape, so the client sees two different error
formats depending on how it failed.

One caveat about the catch-all: it is installed in Starlette's `ServerErrorMiddleware`,
the outermost layer, which sends the response and then **re-raises** so the server
logs the traceback. That is what you want in production, and it is why phase 11's
test client passes `raise_app_exceptions=False` — otherwise a test asserting on a 500
gets the exception instead of the response.

## app/core/middleware.py

```python
import uuid
from collections.abc import Awaitable, Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Bind one id to everything logged while handling a request.

    structlog's contextvars are the mechanism that makes this work under async: each
    request runs in its own context, so concurrent requests do not interleave ids.
    Passing the id down through function arguments instead would mean threading it
    through every service signature in the project.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        structlog.contextvars.bind_contextvars(request_id=request_id)
        try:
            response = await call_next(request)
        finally:
            # Clear in `finally`: worker tasks are reused across requests, and a
            # leaked contextvar tags the next request with the previous request's id.
            structlog.contextvars.clear_contextvars()
        response.headers["x-request-id"] = request_id
        return response
```

Honouring an inbound `x-request-id` is what lets a trace survive the hop from the
frontend or an ingress proxy; generating a fresh one only when it is absent keeps the
id stable across the whole call chain.

## app/core/logging.py

```python
import logging

import structlog

from app.core.stage import Stage, is_local_like


def configure_logging(stage: Stage) -> None:
    renderer = (
        structlog.dev.ConsoleRenderer()
        if is_local_like(stage)
        else structlog.processors.JSONRenderer()
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,  # pulls in request_id
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.DEBUG if is_local_like(stage) else logging.INFO
        ),
        cache_logger_on_first_use=True,
    )
```

Human-readable colours locally, one JSON object per line in production — because in
production the reader is a log aggregator, and a pretty-printed multi-line traceback
becomes a dozen unrelated log entries.

## app/health.py

```python
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.schemas import CamelModel
from app.db.session import get_session

router = APIRouter(tags=["health"])


class HealthRes(CamelModel):
    status: Literal["ok", "degraded"]
    database: Literal["up", "down"]


@router.get("/health", summary="헬스체크")
async def health(
    response: Response, session: Annotated[AsyncSession, Depends(get_session)]
) -> HealthRes:
    try:
        await session.execute(text("SELECT 1"))
        database: Literal["up", "down"] = "up"
    except (SQLAlchemyError, OSError):
        # OSError too, not just SQLAlchemyError. A refused connection, a DNS failure,
        # or a connect timeout is raised by the driver *before* SQLAlchemy has a
        # statement to wrap, so asyncpg's ConnectionRefusedError (an OSError) escapes
        # a SQLAlchemyError-only clause, reaches the catch-all handler, and this probe
        # answers 500 — in exactly the outage it exists to report.
        database = "down"

    if database == "down":
        # 503 so a Kubernetes readiness probe actually removes the pod from the
        # service. A 200 with {"status": "degraded"} looks informative and keeps
        # routing traffic to a pod that cannot serve it.
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthRes(status="ok" if database == "up" else "degraded", database=database)
```

`/api/health` runs a real query. A handler that returns a constant proves only that
the process is running, which `/ping` already told you — and the outage this endpoint
exists to catch is precisely "the process is fine, the database is gone".

Widening the `except` is the only place in this convention where an `OSError` is
swallowed. Everywhere else a connection failure *should* surface as a 500; here it is
the answer the probe is being asked for.

## Gate

`register_exception_handlers(app)` and `RequestIdMiddleware` are wired in
`create_app()`, `configure_logging` runs first, and `/api/health` executes a real
`SELECT 1`. Full verification happens in phase 13, once the app can boot.
