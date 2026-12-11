"""Datos de demostración FICTICIOS.

Los RUT, folios, transportistas y montos son inventados y no corresponden a
personas ni empresas reales. Se usan únicamente para probar la Fase 1.
"""
from __future__ import annotations

from .models import GuiaDespacho, Liquidacion

LIQUIDACIONES: list[Liquidacion] = [
    Liquidacion(
        id="LIQ-2026-0001",
        periodo="2026-11",
        transportista="Transportes Demo Uno SpA",
        rut="99.111.222-3",
        monto_clp=1850000,
        estado="emitida",
        guias=[
            GuiaDespacho(
                folio="GD-100001",
                transportista="Transportes Demo Uno SpA",
                origen="Santiago",
                destino="Talca",
                monto_clp=650000,
            ),
            GuiaDespacho(
                folio="GD-100002",
                transportista="Transportes Demo Uno SpA",
                origen="Talca",
                destino="Chillán",
                monto_clp=1200000,
            ),
        ],
    ),
    Liquidacion(
        id="LIQ-2026-0002",
        periodo="2026-11",
        transportista="Carga Sur Ficticia Ltda",
        rut="98.333.444-5",
        monto_clp=2400000,
        estado="en revisión",
        guias=[
            GuiaDespacho(
                folio="GD-200001",
                transportista="Carga Sur Ficticia Ltda",
                origen="Concepción",
                destino="Los Ángeles",
                monto_clp=900000,
            ),
            GuiaDespacho(
                folio="GD-200002",
                transportista="Carga Sur Ficticia Ltda",
                origen="Los Ángeles",
                destino="Temuco",
                monto_clp=1500000,
            ),
        ],
    ),
    Liquidacion(
        id="LIQ-2026-0003",
        periodo="2026-10",
        transportista="Rutas Andinas Ejemplo SpA",
        rut="97.555.666-7",
        monto_clp=980000,
        estado="pagada",
        guias=[
            GuiaDespacho(
                folio="GD-300001",
                transportista="Rutas Andinas Ejemplo SpA",
                origen="Rancagua",
                destino="Santiago",
                monto_clp=980000,
            ),
        ],
    ),
]
