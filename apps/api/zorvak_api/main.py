"""FastAPI application factory and ASGI entrypoint.

This assembly wires module routers under ``/api/v1``. Business rules live in
``backend.modules``; nothing here computes workload or recommendations.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from zorvak_api import system
from zorvak_api.errors import ERROR_RESPONSES, install_error_handlers
from zorvak_api.middleware import RequestIdMiddleware, SecurityHeadersMiddleware
from zorvak_api.settings import Settings, get_settings

API_PREFIX = "/api/v1"
API_VERSION = "0.1.0"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title="Falay Workload Intelligence API",
        version=API_VERSION,
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs" if settings.api_docs_enabled else None,
        redoc_url=None,
        responses=ERROR_RESPONSES,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    install_error_handlers(app)
    app.include_router(system.router, prefix=API_PREFIX)
    return app


app = create_app()
