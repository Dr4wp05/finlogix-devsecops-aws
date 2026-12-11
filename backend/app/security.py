"""Autenticación de usuarios y emisión/validación de JWT HS256."""
from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from .config import Settings

REQUIRED_CLAIMS = ("sub", "iss", "iat", "nbf", "exp", "jti")


class TokenError(Exception):
    """Token ausente, expirado, alterado o con claims incompletos."""


def _constant_time_compare(candidate: str, expected: str) -> bool:
    """Compara hashes SHA-256 para no filtrar longitud por temporización."""
    left = hashlib.sha256(candidate.encode("utf-8")).digest()
    right = hashlib.sha256(expected.encode("utf-8")).digest()
    return hmac.compare_digest(left, right)


def authenticate_user(username: str, password: str, settings: Settings) -> bool:
    """Verifica credenciales en tiempo constante (ambas comparaciones)."""
    user_ok = _constant_time_compare(username, settings.admin_user)
    pass_ok = _constant_time_compare(password, settings.admin_pass)
    return user_ok and pass_ok


def create_access_token(subject: str, settings: Settings) -> tuple[str, int]:
    """Emite un JWT HS256 con los claims mínimos exigidos."""
    now = datetime.now(timezone.utc)
    expires_in = settings.jwt_expires_minutes * 60
    payload = {
        "sub": subject,
        "iss": settings.jwt_issuer,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(
        payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
    )
    return token, expires_in


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Valida firma, emisor, vigencia y presencia de todos los claims."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            options={"require": list(REQUIRED_CLAIMS)},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Token inválido o expirado") from exc

    subject = claims.get("sub")
    if not subject or not isinstance(subject, str):
        raise TokenError("Token sin sujeto válido")
    return claims
