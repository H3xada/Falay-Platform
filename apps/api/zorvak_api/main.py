"""FastAPI application factory and ASGI entrypoint.

This assembly wires module routers under ``/api/v1``. Business rules live in
``backend.modules``; nothing here computes workload or recommendations.
"""

import pathlib
from datetime import timedelta

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.modules.ai_intelligence import public as ai
from backend.modules.availability import public as availability
from backend.modules.employees import public as employees
from backend.modules.identity import public as identity
from backend.modules.organizations import public as organizations
from backend.modules.tasks import public as tasks
from backend.modules.workload import public as workload
from backend.shared.infrastructure.db import make_engine, make_session_factory
from zorvak_api import system
from zorvak_api.errors import ERROR_RESPONSES, install_error_handlers
from zorvak_api.middleware import RequestIdMiddleware, SecurityHeadersMiddleware
from zorvak_api.settings import Settings, get_settings

API_PREFIX = "/api/v1"
API_VERSION = "0.1.0"
DATA_DIR = pathlib.Path(__file__).resolve().parents[3] / ".data"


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
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "Idempotency-Key",
            "X-Request-ID",
            "X-CSRF-Token",
        ],
        expose_headers=["X-Request-ID"],
    )
    install_error_handlers(app)

    if settings.database_url:
        app.state.session_factory = make_session_factory(make_engine(settings.database_url))
    app.state.auth_config = identity.AuthConfig(
        session_ttl=timedelta(hours=settings.session_ttl_hours),
        secure_cookies=settings.env == "production",
        allow_registration=settings.allow_registration,
    )

    app.state.ai_runtime = ai.AIRuntime(
        server_model=ai.build_model(
            ai.AIConfig(
                provider=settings.ai_provider,
                base_url=settings.ai_base_url,
                api_key=settings.ai_api_key.get_secret_value() if settings.ai_api_key else None,
                model=settings.ai_model,
                timeout_seconds=settings.ai_timeout_seconds,
            )
        ),
        secret_box=ai.load_secret_box(
            settings.secret_key.get_secret_value() if settings.secret_key else None,
            production=settings.env == "production",
            data_dir=DATA_DIR,
        ),
        allow_private_network=settings.ai_private_network_allowed,
        timeout_seconds=settings.ai_timeout_seconds,
    )

    app.include_router(system.router, prefix=API_PREFIX)
    app.include_router(identity.router, prefix=API_PREFIX)
    app.include_router(organizations.router, prefix=API_PREFIX)
    app.include_router(employees.router, prefix=API_PREFIX)
    app.include_router(availability.router, prefix=API_PREFIX)
    app.include_router(tasks.router, prefix=API_PREFIX)
    app.include_router(workload.router, prefix=API_PREFIX)
    app.include_router(ai.router, prefix=API_PREFIX)
    return app


app = create_app()
