"""Ponto de entrada da API (application factory)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from rdr2.api import health
from rdr2.auth.tokens import JwksTokenVerifier, TokenVerifier
from rdr2.catalog.router import router as catalog_router
from rdr2.core.config import Settings, get_settings
from rdr2.core.errors import register_error_handlers
from rdr2.core.middleware import MaxBodySizeMiddleware, SecurityHeadersMiddleware
from rdr2.db.session import create_engine, create_sessionmaker
from rdr2.progress.router import router as progress_router
from rdr2.users.router import router as users_router


def build_token_verifier(settings: Settings) -> TokenVerifier | None:
    if settings.jwks_url is None or settings.jwt_issuer is None:
        if settings.is_production:
            raise RuntimeError("RDR2_SUPABASE_URL é obrigatório em produção.")
        return None
    return JwksTokenVerifier(
        settings.jwks_url,
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
        algorithms=settings.jwt_algorithms,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    docs_enabled = not settings.is_production

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings.database_url.get_secret_value())
        app.state.sessionmaker = create_sessionmaker(engine)
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )
    app.state.token_verifier = build_token_verifier(settings)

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
    app.include_router(catalog_router)
    app.include_router(progress_router)
    app.include_router(users_router)
    return app


app = create_app()
