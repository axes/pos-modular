from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Categoria, Producto, StockSucursal


def disponibilidad(stock: int) -> str:
    if stock <= 0:
        return "agotado"
    if stock <= settings.umbral_pocas_unidades:
        return "pocas"
    return "disponible"


def listar_categorias(db: Session) -> list[Categoria]:
    return list(db.scalars(select(Categoria).order_by(Categoria.orden)))


def _filtrar(stmt, q: str | None, categoria: str | None):
    if q and q.strip():
        patron = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(Producto.nombre).like(patron), func.lower(Producto.sku).like(patron)))
    if categoria:
        stmt = stmt.where(Producto.id_categoria == categoria)
    return stmt


def buscar_productos(db: Session, q: str | None = None, categoria: str | None = None) -> list[Producto]:
    stmt = _filtrar(select(Producto).where(Producto.activo.is_(True)), q, categoria)
    return list(db.scalars(stmt.order_by(Producto.id_producto)))


def catalogo_sucursal(
    db: Session, id_sucursal: int, q: str | None = None, categoria: str | None = None, solo_vendibles: bool = False
) -> list[dict]:
    """Productos activos con el stock y la disponibilidad de una sucursal."""
    stock = func.coalesce(StockSucursal.cantidad, 0)
    stmt = (
        select(Producto, stock)
        .outerjoin(
            StockSucursal,
            (StockSucursal.id_producto == Producto.id_producto) & (StockSucursal.id_sucursal == id_sucursal),
        )
        .where(Producto.activo.is_(True))
    )
    stmt = _filtrar(stmt, q, categoria)
    if solo_vendibles:
        stmt = stmt.where(stock > 0)
    filas = db.execute(stmt.order_by(Producto.id_producto)).all()
    return [producto_con_stock(p, s) for p, s in filas]


def producto_con_stock(p: Producto, stock: int) -> dict:
    return {
        "id_producto": p.id_producto,
        "sku": p.sku,
        "nombre": p.nombre,
        "id_categoria": p.id_categoria,
        "precio": p.precio,
        "imagen_ref": p.imagen_ref,
        "stock": int(stock),
        "disponibilidad": disponibilidad(int(stock)),
    }


def obtener_producto(db: Session, id_producto: str) -> Producto | None:
    return db.get(Producto, id_producto)


def obtener_por_sku(db: Session, sku: str) -> Producto | None:
    """Usado por el lector de código de barras: coincidencia exacta, sin distinguir mayúsculas."""
    return db.scalar(select(Producto).where(func.lower(Producto.sku) == sku.strip().lower()))


def stock_de(db: Session, id_sucursal: int, id_producto: str) -> int:
    fila = db.get(StockSucursal, (id_sucursal, id_producto))
    return fila.cantidad if fila else 0
