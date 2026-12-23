"""The internal application (port HERD_INTERNAL_PORT): probes, metrics and the
internal collab API. In a process that runs the worker, `/ready` also needs the
worker's loop to be running and to reach the database.

Never reachable through the public port and not part of the public OpenAPI document.
`/internal/*` needs the header `X-Herd-Internal-Token` equal to HERD_INTERNAL_TOKEN
(compared in constant time); without a configured token it answers 503.
"""

import asyncio
import hmac
import logging
from typing import Protocol

import httpx
from fastapi import APIRouter, Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.body_limit import BodyLimitMiddleware
from app.core.config import get_settings
from app.core.db import get_database
from app.core.errors import AppError, Unauthorized, UnhandledErrorMiddleware, install_error_handlers
from app.core.metrics import render_metrics
from app.core.migrations import schema_is_compatible
from app.core.request_context import FreshContext
from app.modules.mcp_catalog.loader import catalog
from app.modules.wiki.collab_router import router as collab_router

logger = logging.getLogger(__name__)

READY_TIMEOUT_SECONDS = 2.0
COLLAB_METRICS_TIMEOUT_SECONDS = 1.0
INTERNAL_TOKEN_HEADER = "x-herd-internal-token"  # noqa: S105 (a header name)
# A live save carries a Yjs state of up to 5 MB in base64 and up to 200,000 characters.
INTERNAL_MAX_BODY_BYTES = 9 * 1024 * 1024


class InternalDisabled(AppError):
    status_code = 503
    code = "internal.disabled"


async def internal_token_guard(request: Request) -> None:
    settings = get_settings()
    expected = settings.internal_token
    if expected is None:
        raise InternalDisabled()
    given = request.headers.get(INTERNAL_TOKEN_HEADER, "").encode("utf-8")
    # The current token and, during a rotation, the previous one (J12 c); both compared
    # in constant time, every time.
    taken = [expected, settings.internal_token_previous]
    matches = [hmac.compare_digest(given, t.get_secret_value().encode()) for t in taken if t]
    if not any(matches):
        raise Unauthorized(code="internal.unauthorized")


def internal_router() -> APIRouter:
    internal = APIRouter(prefix="/internal", dependencies=[Depends(internal_token_guard)])
    internal.include_router(collab_router)
    return internal


class Readiness(Protocol):
    """Something in the process whose state `/ready` reports too (the worker)."""

    @property
    def ready(self) -> bool: ...


def get_engine() -> AsyncEngine:
    return get_database().engine


def _not_ready(reason: str) -> JSONResponse:
    return JSONResponse(status_code=503, content={"status": "not_ready", "reason": reason})


async def _collab_metrics(url: str) -> bytes:
    """The collab child's /metrics (role all), or nothing when it does not answer."""
    try:
        async with httpx.AsyncClient(timeout=COLLAB_METRICS_TIMEOUT_SECONDS) as client:
            response = await client.get(url)
    except httpx.HTTPError as exc:
        logger.warning("collab metrics unreachable", extra={"error": type(exc).__name__})
        return b""
    return response.content if response.status_code == 200 else b""


def create_internal_app(
    *, worker: Readiness | None = None, collab_metrics_url: str | None = None
) -> FastAPI:
    """With `worker`, `/ready` also waits for the worker's loop (roles worker and all).
    With `collab_metrics_url` (role all: the collab child on 127.0.0.1, which no scraper
    reaches), `/metrics` adds the child's metrics (its memory budget, review M4-1 P12)."""
    app = FastAPI(title="to-herd-cats-ai internal", openapi_url=None, docs_url=None, redoc_url=None)
    app.state.collab_metrics_url = collab_metrics_url
    app.add_middleware(BodyLimitMiddleware, max_bytes=INTERNAL_MAX_BODY_BYTES)
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(FreshContext)  # outermost: no context of an earlier request
    install_error_handlers(app)
    app.include_router(internal_router())

    @app.get("/health")
    async def health() -> dict[str, str]:
        """Liveness: the process answers. No database, so a database outage restarts nothing."""
        return {"status": "ok"}

    @app.get("/ready", response_model=None)
    async def ready(engine: AsyncEngine = Depends(get_engine)) -> dict[str, str] | JSONResponse:
        try:
            async with asyncio.timeout(READY_TIMEOUT_SECONDS):
                async with engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
                compatible = await schema_is_compatible(engine)
        except Exception as exc:  # any failure to reach the database means "not ready"
            logger.warning("readiness: database unreachable", extra={"error": type(exc).__name__})
            return _not_ready("database")
        if not compatible:
            return _not_ready("migrations")
        if worker is not None and not worker.ready:
            return _not_ready("worker")
        return {"status": "ready"}

    @app.get("/metrics")
    async def metrics() -> Response:
        if get_settings().role not in ("worker", "convert"):
            catalog()  # an operator's changed file shows without anyone reading it
        body, content_type = render_metrics()
        if collab_metrics_url is not None:
            body += await _collab_metrics(collab_metrics_url)
        return Response(content=body, media_type=content_type)

    return app
