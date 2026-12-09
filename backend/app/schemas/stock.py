from pydantic import BaseModel, Field

from app.models import MotivoAjuste, TipoMovimiento
from app.tiempo import FechaHora


class ItemAjuste(BaseModel):
    id_producto: str = Field(max_length=20)
    cantidad: int = Field(gt=0, le=100_000)


class AjusteStockIn(BaseModel):
    tipo: TipoMovimiento = Field(description="asignacion_inicial | incremento | decremento")
    motivo: MotivoAjuste | None = Field(default=None, description="Obligatorio en decrementos")
    observacion: str | None = Field(default=None, max_length=300)
    items: list[ItemAjuste] = Field(min_length=1, max_length=500)


class MovimientoOut(BaseModel):
    id_movimiento: int
    id_sucursal: int
    id_producto: str
    producto: str
    tipo: TipoMovimiento
    cantidad: int
    saldo: int
    motivo: MotivoAjuste | None
    observacion: str | None
    usuario: str | None
    id_venta: int | None
    fecha: FechaHora
