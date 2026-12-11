"""Modelos Pydantic de request/response de LogixPay-API."""
from __future__ import annotations

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str = "ok"
    service: str


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class GuiaDespacho(BaseModel):
    folio: str
    transportista: str
    origen: str
    destino: str
    monto_clp: int = Field(ge=0)


class Liquidacion(BaseModel):
    id: str
    periodo: str
    transportista: str
    rut: str
    monto_clp: int = Field(ge=0)
    estado: str
    guias: list[GuiaDespacho] = Field(default_factory=list)


class LiquidacionesResponse(BaseModel):
    total: int = Field(ge=0)
    items: list[Liquidacion] = Field(default_factory=list)
