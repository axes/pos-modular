"""Surtido de la sucursal: qué productos se ofrecen, a qué precio (normal / evento) y si están visibles."""

from sqlalchemy.orm import Session

from app.errors import DatoInvalido, NoEncontrado
from app.models import Producto
from app.services import stock as stock_svc
from app.services import sucursales


def configurar(db: Session, id_sucursal: int, id_producto: str, cambios: dict):
    sucursales.obtener(db, id_sucursal)
    if not db.get(Producto, id_producto):
        raise NoEncontrado("Producto no encontrado")
    ps = stock_svc.item(db, id_sucursal, id_producto, crear=True)
    for k, v in cambios.items():
        setattr(ps, k, v)
    if ps.precio_evento is not None and ps.precio_evento > ps.precio_lista:
        db.rollback()
        raise DatoInvalido("El precio de evento no puede ser mayor que el precio normal")
    db.commit()
    db.refresh(ps)
    return ps


def quitar(db: Session, id_sucursal: int, id_producto: str):
    """Quita el producto del surtido. Si ya tuvo movimientos solo se oculta (se conserva la trazabilidad)."""
    ps = stock_svc.item(db, id_sucursal, id_producto)
    if not ps:
        raise NoEncontrado("El producto no está en el surtido de la sucursal")
    if stock_svc.tiene_movimientos(db, id_sucursal, id_producto) or ps.stock:
        ps.visible = False
        db.commit()
        return {"accion": "oculto", "motivo": "Tiene movimientos de stock; se oculta en lugar de eliminar"}
    db.delete(ps)
    db.commit()
    return {"accion": "eliminado"}
