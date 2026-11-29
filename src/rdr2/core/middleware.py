"""Middlewares de segurança: headers HTTP e limite de tamanho do corpo."""

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    # A API só serve JSON; nada dela deve ser executado pelo navegador.
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}

# A documentação interativa precisa carregar scripts; ela só existe fora de produção.
DOCS_PATHS = ("/docs", "/redoc")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, hsts: bool) -> None:
        super().__init__(app)
        self._hsts = hsts

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            if name == "Content-Security-Policy" and request.url.path.startswith(DOCS_PATHS):
                continue
            response.headers.setdefault(name, value)
        if self._hsts:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=63072000; includeSubDomains"
            )
        return response


class MaxBodySizeMiddleware(BaseHTTPMiddleware):
    """Rejeita corpos maiores que o limite, pelo Content-Length declarado."""

    def __init__(self, app: ASGIApp, *, max_bytes: int) -> None:
        super().__init__(app)
        self._max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        content_length = request.headers.get("content-length")
        if content_length is not None:
            if not content_length.isdigit():
                return JSONResponse({"detail": "Content-Length inválido."}, status_code=400)
            if int(content_length) > self._max_bytes:
                return JSONResponse(
                    {"detail": "Corpo da requisição grande demais."}, status_code=413
                )
        return await call_next(request)
