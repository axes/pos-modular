from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import EstadoCaja, EstadoVenta

MAX_CANTIDAD = 9  # regla heredada del prototipo; ajustable


class AbrirCajaIn(BaseModel):
    terminal: str = Field(min_length=1, max_length=40, examples=["Caja 1"])
    id_usuario: int | None = None


class CajaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_caja: int
    terminal: str
    id_usuario_apertura: int | None
    fecha_apertura: datetime
    fecha_cierre: datetime | None
    estado: EstadoCaja


class ResumenCaja(CajaOut):
    ventas_por_estado: dict[str, int]
    total_pagado: int


class CrearVentaIn(BaseModel):
    id_caja: int
    origen: str = Field(default="cajero", pattern="^(cajero|totem)$")
    id_usuario: int | None = None


class AgregarItemIn(BaseModel):
    id_producto: str | None = Field(default=None, max_length=20)
    sku: str | None = Field(default=None, max_length=40, description="Alternativa a id_producto (lector de código)")
    cantidad: int = Field(default=1, ge=1, le=MAX_CANTIDAD)


class CantidadIn(BaseModel):
    cantidad: int = Field(ge=0, le=MAX_CANTIDAD, description="0 elimina el ítem")


class DetalleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_producto: str
    nombre: str
    cantidad: int
    precio_unitario: int
    subtotal: int


class VentaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_venta: int
    numero: str
    fecha_hora: datetime
    id_caja: int | None
    id_usuario: int | None
    origen: str
    estado: EstadoVenta
    total: int
    cantidad_items: int
    detalles: list[DetalleOut]
