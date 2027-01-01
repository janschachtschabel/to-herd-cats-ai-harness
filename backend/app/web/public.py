"""The public application (port HERD_PUBLIC_PORT)."""

import asyncio
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.body_limit import BodyLimitMiddleware, RouteLimit
from app.core.config import Settings, get_settings
from app.core.db import get_database
from app.core.errors import UnhandledErrorMiddleware, install_error_handlers
from app.core.nul_guard import NulGuardMiddleware
from app.core.request_context import RequestContextMiddleware
from app.core.request_log import RequestLogMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.telemetry import configure_tracing
from app.demo.runner import DemoRunner
from app.mcp.endpoint import router as mcp_endpoint
from app.modules.backups.replacing import replace_runner
from app.modules.boards.images import IMAGE_MAX_BYTES
from app.modules.maintenance.cache import in_maintenance, maintenance_cache
from app.modules.maintenance.middleware import MaintenanceMiddleware
from app.modules.messaging.live import LiveHub
from app.modules.search import load_mark, model_install, near
from app.modules.skills.transfer import MAX_IMPORT_BYTES as SKILL_IMPORT_MAX_BYTES
from app.modules.users.photo import PHOTO_MAX_BYTES
from app.version import app_version
from app.web.api_routes import api_router
from app.web.collab_proxy import router as collab_relay
from app.web.spa import mount_spa


def body_limits(settings: Settings) -> list[RouteLimit]:
    """The routes that take files, with their own request body limit."""
    return [
        RouteLimit(
            "POST", re.compile(r"/api/pages/[^/]+/attachments"), settings.attachment_max_bytes
        ),
        RouteLimit("POST", re.compile(r"/api/spaces/[^/]+/import"), settings.import_max_bytes),
        RouteLimit("POST", re.compile(r"/api/skills/import"), SKILL_IMPORT_MAX_BYTES),
        RouteLimit(
            "POST",
            re.compile(r"/api/calendars/[^/]+/import"),
            settings.calendar_import_max_bytes,
        ),
        RouteLimit("PUT", re.compile(r"/api/auth/me/photo"), PHOTO_MAX_BYTES),
        RouteLimit("POST", re.compile(r"/api/boards/[^/]+/images"), IMAGE_MAX_BYTES),
        RouteLimit("PUT", re.compile(r"/api/obsidian/vault/files"), settings.attachment_max_bytes),
        RouteLimit("POST", re.compile(r"/api/backups/archives"), settings.backup_upload_max_bytes),
    ]


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """The live hub (`app.state.live`) listens while the app serves, and so does the
    process's maintenance cache, which ends the live streams when maintenance begins.
    A replace or a demo load an owner started in this process (`backups/replacing.py`,
    `demo/runner.py`) is cancelled when it stops. The embedding model begins to load
    beside it (`search/near.warm`), nothing waits for it. Uvicorn runs this; apps driven
    without a lifespan (ASGI tests) have a hub that is not running, and `/api/stream`
    answers 503 there."""
    hub: LiveHub = app.state.live
    cache = maintenance_cache()
    await hub.start(get_database())
    await cache.start(get_database())
    cache.on_start.append(hub.close_all)
    await asyncio.to_thread(model_install.tidy, get_settings())
    warming = asyncio.create_task(_warm_search())
    try:
        yield
    finally:
        warming.cancel()
        load_mark.leave()  # stopped in good order while the model loads: no crash
        model_install.installer().cancel()  # its thread ends with the process anyway
        await replace_runner().stop()
        await app.state.demo.stop()
        cache.on_start.remove(hub.close_all)
        await cache.stop()
        await hub.stop()


async def _warm_search() -> None:
    if not in_maintenance():  # a restore may hold the tables: the first search loads it
        await near.warm(get_database().session_factory)


def create_public_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title="to-herd-cats-ai",
        version=app_version(),
        lifespan=_lifespan,
        openapi_url="/api/openapi.json",
        # Swagger UI loads its scripts from a CDN: never in production, where the
        # browser makes no third-party requests. /api/openapi.json stays.
        docs_url=None if settings.environment == "production" else "/api/docs",
        redoc_url=None,
    )
    # Added first is innermost: errors are answered before the request line is written.
    app.add_middleware(NulGuardMiddleware)
    app.add_middleware(
        BodyLimitMiddleware, max_bytes=settings.max_body_bytes, routes=body_limits(settings)
    )
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(MaintenanceMiddleware)  # 503 in maintenance, from the cache alone
    # Swagger UI (outside production only) loads its scripts from a CDN: no API policy.
    docs = () if app.docs_url is None else (app.docs_url,)
    app.add_middleware(SecurityHeadersMiddleware, exempt=docs)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(RequestLogMiddleware)
    install_error_handlers(app)
    configure_tracing(app, settings)
    app.state.live = LiveHub(max_lag_seconds=settings.live_max_lag_seconds)
    app.state.demo = DemoRunner(lambda: app)  # an owner's demo load runs in this process
    app.include_router(api_router())
    app.include_router(collab_relay)  # WebSocket /collab/{page_id}
    app.include_router(mcp_endpoint)  # /mcp: bearer tokens, no CSRF, no cookies

    if settings.environment == "test":
        from app.web.test_routes import router as test_router

        app.include_router(test_router, prefix="/api")
    if settings.static_dir is not None:
        mount_spa(app, settings.static_dir)  # last: it answers every other path
    return app
