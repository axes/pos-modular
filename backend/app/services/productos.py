from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Categoria, Disponibilidad, Producto


def listar_categorias(db: Session) -> list[Categoria]:
    return list(db.scalars(select(Categoria).order_by(Categoria.orden)))


def buscar_productos(
    db: Session, q: str | None = None, categoria: str | None = None, solo_vendibles: bool = False
) -> list[Producto]:
    stmt = select(Producto).where(Producto.activo.is_(True))
    if q and q.strip():
        patron = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(Producto.nombre).like(patron), func.lower(Producto.sku).like(patron)))
    if categoria:
        stmt = stmt.where(Producto.id_categoria == categoria)
    if solo_vendibles:
        stmt = stmt.where(Producto.disponibilidad != Disponibilidad.agotado)
    return list(db.scalars(stmt.order_by(Producto.id_producto)))


def obtener_producto(db: Session, id_producto: str) -> Producto | None:
    return db.get(Producto, id_producto)


def obtener_por_sku(db: Session, sku: str) -> Producto | None:
    """Usado por el lector de código de barras: coincidencia exacta, sin distinguir mayúsculas."""
    return db.scalar(select(Producto).where(func.lower(Producto.sku) == sku.strip().lower()))
