"""Configuración cargada obligatoriamente desde variables de entorno.

En local se cargan mediante `.env` (ignorado por Git) y en AWS se inyectan
desde SSM Parameter Store (SecureString) o AWS Secrets Manager.
"""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel, Field, ValidationError, field_validator

JWT_SECRET_MIN_LENGTH = 32
ADMIN_PASS_MIN_LENGTH = 12
JWT_EXPIRES_MIN_MINUTES = 1
JWT_EXPIRES_MAX_MINUTES = 1440


class SettingsError(RuntimeError):
    """Configuración incompleta o inválida."""


class Settings(BaseModel):
    """Parámetros de configuración ya validados."""

    jwt_secret: str = Field(min_length=JWT_SECRET_MIN_LENGTH)
    admin_user: str = Field(min_length=1, max_length=128)
    admin_pass: str = Field(min_length=ADMIN_PASS_MIN_LENGTH)
    jwt_expires_minutes: int = Field(
        ge=JWT_EXPIRES_MIN_MINUTES, le=JWT_EXPIRES_MAX_MINUTES
    )
    cors_allow_origins: list[str] = Field(default_factory=list)
    jwt_issuer: str = "logixpay-api"
    jwt_algorithm: str = "HS256"

    @field_validator("cors_allow_origins")
    @classmethod
    def _reject_wildcard(cls, origins: list[str]) -> list[str]:
        if any("*" in origin for origin in origins):
            raise ValueError(
                "CORS_ALLOW_ORIGINS no puede contener el comodín '*'"
            )
        return origins


def _read_required(name: str) -> str:
    """Exige que la variable de entorno exista y no esté vacía."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise SettingsError(f"Variable de entorno obligatoria faltante: {name}")
    return value


def _read_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise SettingsError(f"{name} debe ser un número entero") from exc


def _read_origins(name: str) -> list[str]:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return []
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Carga única (cacheada) de la configuración del servicio."""
    try:
        return Settings(
            jwt_secret=_read_required("JWT_SECRET"),
            admin_user=_read_required("APP_ADMIN_USER"),
            admin_pass=_read_required("APP_ADMIN_PASS"),
            jwt_expires_minutes=_read_int("JWT_EXPIRES_MINUTES", 60),
            cors_allow_origins=_read_origins("CORS_ALLOW_ORIGINS"),
        )
    except ValidationError as exc:
        fields = ", ".join(
            sorted({str(error["loc"][0]) for error in exc.errors()})
        )
        raise SettingsError(f"Configuración inválida en: {fields}") from exc