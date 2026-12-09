from pydantic import BaseModel, Field

from app.models import EstadoPago, EstadoTurno, EstadoVenta
from app.services.ventas import MAX_CANTIDAD
from app.tiempo import FechaHora


class AbrirTurnoIn(BaseModel):
    monto_inicial: int = Field(default=0, ge=0, le=100_000_000, description="Efectivo inicial en caja (CLP)")


class CerrarTurnoIn(BaseModel):
    monto_contado: int | None = Field(default=None, ge=0, le=100_000_000, description="Efectivo contado al cierre")


class TurnoOut(BaseModel):
    id_turno: int
    id_sucursal: int
    id_terminal: int
    terminal: str
    id_usuario: int
    cajero: str
    apertura: FechaHora
    cierre: FechaHora | None
    estado: EstadoTurno
    monto_inicial: int
    ventas_por_estado: dict[str, int]
    total_vendido: int
    total_por_medio: dict[str, int]
    efectivo_esperado: int
    monto_contado: int | None
    diferencia: int | None


class AgregarItemIn(BaseModel):
    id_producto: str | None = Field(default=None, max_length=20)
    sku: str | None = Field(default=None, max_length=40, description="Alternativa a id_producto (lector de código)")
    cantidad: int = Field(default=1, ge=1, le=MAX_CANTIDAD)


class CantidadIn(BaseModel):
    cantidad: int = Field(ge=0, le=MAX_CANTIDAD, description="0 elimina el ítem")


class PagoIn(BaseModel):
    medio: str = Field(pattern="^(tarjeta|efectivo)$")
    resultado: str = Field(
        default="aprobado", pattern="^(aprobado|rechazado)$", description="SIMULACIÓN: resultado del pago"
    )
    clave_idempotencia: str | None = Field(
        default=None, max_length=80, description="Evita cobrar dos veces si se reintenta la solicitud"
    )


class AnularIn(BaseModel):
    motivo: str = Field(min_length=5, max_length=300)


class DetalleOut(BaseModel):
    id_producto: str
    nombre: str
    cantidad: int
    precio_unitario: int
    subtotal: int


class PagoOut(BaseModel):
    estado: EstadoPago
    medio: str
    monto: int
    identificador_externo: str | None
    detalle: str | None


class VentaOut(BaseModel):
    id_venta: int
    numero: str
    fecha_hora: FechaHora
    id_sucursal: int
    id_terminal: int
    terminal: str
    id_turno: int | None
    id_usuario: int | None
    cajero: str | None
    origen: str
    estado: EstadoVenta
    total: int
    cantidad_items: int
    medio_pago: str | None
    fecha_pago: FechaHora | None
    motivo_anulacion: str | None
    ultimo_pago: PagoOut | None
    detalles: list[DetalleOut]


class ResumenSucursal(BaseModel):
    id_sucursal: int
    ventas_por_estado: dict[str, int]
    total_vendido: int
    total_por_medio: dict[str, int]
    unidades_vendidas: int
