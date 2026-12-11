"""LogixPay-API: superficie mínima, autenticación JWT y cabeceras defensivas."""
from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import __version__
from .config import get_settings
from .data import LIQUIDACIONES
from .models import (
    Health,
    LiquidacionesResponse,
    LoginRequest,
    LoginResponse,
)
from .security import (
    TokenError,
    authenticate_user,
    create_access_token,
    decode_access_token,
)

settings = get_settings()

app = FastAPI(
    title="LogixPay-API",
    version=__version__,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

if settings.cors_allow_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
        max_age=600,
    )

bearer_scheme = HTTPBearer(auto_error=False)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Cabeceras defensivas aplicadas a todas las respuestas."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


def require_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """Dependencia que exige un Bearer JWT válido."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return decode_access_token(credentials.credentials, settings)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@app.get("/health", response_model=Health, tags=["sistema"])
async def health() -> Health:
    return Health(status="ok", service="logixpay-api")


@app.post(
    "/api/v1/auth/login", response_model=LoginResponse, tags=["auth"]
)
async def login(payload: LoginRequest) -> LoginResponse:
    if not authenticate_user(payload.username, payload.password, settings):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token, expires_in = create_access_token(payload.username, settings)
    return LoginResponse(access_token=token, expires_in=expires_in)


@app.get(
    "/api/v1/liquidaciones",
    response_model=LiquidacionesResponse,
    tags=["liquidaciones"],
)
async def listar_liquidaciones(
    claims: dict[str, Any] = Depends(require_user),
) -> LiquidacionesResponse:
    # El sujeto autenticado se usará en Fase 2 para filtrado por cliente.
    _ = claims
    return LiquidacionesResponse(
        total=len(LIQUIDACIONES), items=LIQUIDACIONES
    )
