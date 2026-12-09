"""Reglas de la venta. Precios y totales siempre se calculan en el servidor (CLP enteros)."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import Caja, DetalleVenta, Disponibilidad, EstadoCaja, EstadoVenta, Producto, Usuario, Venta
from app.schemas.venta import MAX_CANTIDAD
from app.services.productos import obtener_por_sku

EDITABLES = (EstadoVenta.abierta,)
CANCELABLES = (EstadoVenta.abierta, EstadoVenta.pendiente_pago)


def numero_venta(id_venta: int) -> str:
    return f"V-{id_venta:06d}"


def obtener_venta(db: Session, id_venta: int) -> Venta:
    venta = db.scalar(
        select(Venta)
        .where(Venta.id_venta == id_venta)
        .options(selectinload(Venta.detalles).selectinload(DetalleVenta.producto))
    )
    if not venta:
        raise NoEncontrado("Venta no encontrada")
    return venta


def crear_venta(db: Session, id_caja: int, origen: str = "cajero", id_usuario: int | None = None) -> Venta:
    caja = db.get(Caja, id_caja)
    if not caja:
        raise NoEncontrado("Caja no encontrada")
    if caja.estado != EstadoCaja.abierta:
        raise ConflictoRegla("La caja está cerrada; abra una caja para vender")
    if id_usuario is not None and not db.get(Usuario, id_usuario):
        raise NoEncontrado("Usuario no encontrado")
    venta = Venta(id_caja=id_caja, origen=origen, id_usuario=id_usuario)
    db.add(venta)
    db.commit()
    return obtener_venta(db, venta.id_venta)


def listar_ventas(db: Session, id_caja: int | None = None, estado: EstadoVenta | None = None) -> list[Venta]:
    stmt = (
        select(Venta)
        .options(selectinload(Venta.detalles).selectinload(DetalleVenta.producto))
        .order_by(Venta.id_venta.desc())
    )
    if id_caja is not None:
        stmt = stmt.where(Venta.id_caja == id_caja)
    if estado:
        stmt = stmt.where(Venta.estado == estado)
    return list(db.scalars(stmt))


def _venta_editable(db: Session, id_venta: int) -> Venta:
    venta = obtener_venta(db, id_venta)
    if venta.estado not in EDITABLES:
        raise ConflictoRegla(f"La venta está {venta.estado.value} y no se puede modificar")
    return venta


def _producto_vendible(db: Session, id_producto: str | None, sku: str | None) -> Producto:
    if bool(id_producto) == bool(sku):
        raise DatoInvalido("Indique id_producto o sku (solo uno)")
    producto = db.get(Producto, id_producto) if id_producto else obtener_por_sku(db, sku)
    if not producto or not producto.activo:
        raise NoEncontrado("Producto no encontrado en el catálogo")
    if producto.disponibilidad == Disponibilidad.agotado:
        raise ConflictoRegla(f"{producto.nombre}: agotado")
    return producto


def _recalcular(venta: Venta) -> None:
    for d in venta.detalles:
        d.subtotal = d.cantidad * d.precio_unitario
    venta.total = sum(d.subtotal for d in venta.detalles)


def agregar_item(
    db: Session, id_venta: int, id_producto: str | None = None, sku: str | None = None, cantidad: int = 1
) -> Venta:
    """Suma unidades (cada lectura del código de barras agrega una)."""
    venta = _venta_editable(db, id_venta)
    producto = _producto_vendible(db, id_producto, sku)
    detalle = next((d for d in venta.detalles if d.id_producto == producto.id_producto), None)
    nueva = (detalle.cantidad if detalle else 0) + cantidad
    if nueva > MAX_CANTIDAD:
        raise ConflictoRegla(f"Máximo {MAX_CANTIDAD} unidades por producto")
    if detalle:
        detalle.cantidad = nueva
    else:
        # El precio se congela al agregar el producto a la venta.
        venta.detalles.append(
            DetalleVenta(producto=producto, cantidad=nueva, precio_unitario=producto.precio, subtotal=0)
        )
    _recalcular(venta)
    db.commit()
    return obtener_venta(db, id_venta)


def fijar_cantidad(db: Session, id_venta: int, id_producto: str, cantidad: int) -> Venta:
    venta = _venta_editable(db, id_venta)
    detalle = next((d for d in venta.detalles if d.id_producto == id_producto), None)
    if not detalle:
        raise NoEncontrado("El producto no está en la venta")
    if cantidad == 0:
        venta.detalles.remove(detalle)
    else:
        detalle.cantidad = cantidad
    _recalcular(venta)
    db.commit()
    return obtener_venta(db, id_venta)


def quitar_item(db: Session, id_venta: int, id_producto: str) -> Venta:
    return fijar_cantidad(db, id_venta, id_producto, 0)


def cancelar_venta(db: Session, id_venta: int) -> Venta:
    venta = obtener_venta(db, id_venta)
    if venta.estado not in CANCELABLES:
        raise ConflictoRegla(f"La venta está {venta.estado.value} y no se puede cancelar")
    venta.estado = EstadoVenta.cancelada
    db.commit()
    return obtener_venta(db, id_venta)


def venta_a_dict(v: Venta) -> dict:
    return {
        "id_venta": v.id_venta,
        "numero": numero_venta(v.id_venta),
        "fecha_hora": v.fecha_hora,
        "id_caja": v.id_caja,
        "id_usuario": v.id_usuario,
        "origen": v.origen,
        "estado": v.estado,
        "total": v.total,
        "cantidad_items": sum(d.cantidad for d in v.detalles),
        "detalles": [
            {
                "id_producto": d.id_producto,
                "nombre": d.producto.nombre,
                "cantidad": d.cantidad,
                "precio_unitario": d.precio_unitario,
                "subtotal": d.subtotal,
            }
            for d in v.detalles
        ],
    }
