"""Consultas de catálogo: maestro global y surtido por sucursal (precio y stock vigentes)."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.models import Categoria, Producto, ProductoSucursal


def disponibilidad(stock: int) -> str:
    if stock <= 0:
        return "agotado"
    if stock <= settings.umbral_pocas_unidades:
        return "pocas"
    return "disponible"


def imagen_url(p: Producto) -> str | None:
    return f"/media/{p.imagen_archivo}" if p.imagen_archivo else None


def listar_categorias(db: Session, solo_activas: bool = True) -> list[Categoria]:
    stmt = select(Categoria).order_by(Categoria.orden, Categoria.nombre)
    if solo_activas:
        stmt = stmt.where(Categoria.activa.is_(True))
    return list(db.scalars(stmt))


def _filtrar(stmt, q: str | None, categoria: str | None):
    if q and q.strip():
        patron = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Producto.nombre).like(patron),
                func.lower(Producto.sku).like(patron),
                func.lower(Producto.codigo_barras).like(patron),
            )
        )
    if categoria:
        stmt = stmt.where(Producto.id_categoria == categoria)
    return stmt


def buscar_productos(db: Session, q=None, categoria=None, incluir_inactivos: bool = False) -> list[Producto]:
    stmt = select(Producto)
    if not incluir_inactivos:
        stmt = stmt.where(Producto.activo.is_(True))
    return list(db.scalars(_filtrar(stmt, q, categoria).order_by(Producto.nombre)))


def por_codigo(db: Session, codigo: str) -> Producto | None:
    """Lector de código: busca primero por código de barras y luego por SKU (sin distinguir mayúsculas)."""
    c = codigo.strip().lower()
    return db.scalar(select(Producto).where(func.lower(Producto.codigo_barras) == c)) or db.scalar(
        select(Producto).where(func.lower(Producto.sku) == c)
    )


def surtido(
    db: Session,
    id_sucursal: int,
    q=None,
    categoria=None,
    solo_visibles: bool = True,
    solo_con_stock: bool = False,
) -> list[ProductoSucursal]:
    stmt = (
        select(ProductoSucursal)
        .join(Producto)
        .options(selectinload(ProductoSucursal.producto))
        .where(ProductoSucursal.id_sucursal == id_sucursal)
    )
    if solo_visibles:
        stmt = stmt.where(ProductoSucursal.visible.is_(True), Producto.activo.is_(True))
    if solo_con_stock:
        stmt = stmt.where(ProductoSucursal.stock > 0)
    return list(db.scalars(_filtrar(stmt, q, categoria).order_by(Producto.nombre)))


def item_surtido(db: Session, id_sucursal: int, id_producto: str) -> ProductoSucursal | None:
    return db.get(ProductoSucursal, (id_sucursal, id_producto))


def ps_a_dict(ps: ProductoSucursal) -> dict:
    p = ps.producto
    return {
        "id_producto": p.id_producto,
        "sku": p.sku,
        "codigo_barras": p.codigo_barras,
        "nombre": p.nombre,
        "id_categoria": p.id_categoria,
        "imagen_ref": p.imagen_ref,
        "imagen_url": imagen_url(p),
        "stock": ps.stock,
        "disponibilidad": disponibilidad(ps.stock),
        "precio_normal": ps.precio_lista,
        "precio_evento": ps.precio_evento,
        "precio": ps.precio_vigente,
        "visible": ps.visible,
    }


def producto_a_dict(p: Producto) -> dict:
    return {
        "id_producto": p.id_producto,
        "sku": p.sku,
        "codigo_barras": p.codigo_barras,
        "nombre": p.nombre,
        "id_categoria": p.id_categoria,
        "precio": p.precio,
        "imagen_ref": p.imagen_ref,
        "imagen_url": imagen_url(p),
        "activo": p.activo,
    }


def db_get_producto(db: Session, id_producto: str) -> Producto | None:
    return db.get(Producto, id_producto)
