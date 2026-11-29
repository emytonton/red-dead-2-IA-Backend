"""Ponto de entrada da API (application factory)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from rdr2.api import health
from rdr2.core.config import Settings, get_settings
from rdr2.core.errors import register_error_handlers
from rdr2.core.middleware import MaxBodySizeMiddleware, SecurityHeadersMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    docs_enabled = not settings.is_production

    app = FastAPI(
        title=settings.app_name,
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    # O último middleware adicionado é o mais externo.
    app.add_middleware(MaxBodySizeMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        max_age=600,
    )
    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.is_production)

    register_error_handlers(app)
    app.include_router(health.router)
    return app


app = create_app()
