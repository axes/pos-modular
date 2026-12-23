"""Stock por sucursal. Todo cambio queda en MovimientoStock con usuario, motivo, documento y saldo."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import MotivoAjuste, MovimientoStock, Producto, ProductoSucursal, TipoMovimiento, Venta
from app.services import sucursales

TIPOS_MANUALES = (TipoMovimiento.asignacion_inicial, TipoMovimiento.incremento, TipoMovimiento.decremento)
MOTIVOS_DECREMENTO = (
    MotivoAjuste.merma,
    MotivoAjuste.dano,
    MotivoAjuste.perdida,
    MotivoAjuste.devolucion_bodega,
    MotivoAjuste.correccion_conteo,
    MotivoAjuste.otro,
)


def item(db: Session, id_sucursal: int, id_producto: str, crear: bool = False) -> ProductoSucursal | None:
    ps = db.get(ProductoSucursal, (id_sucursal, id_producto))
    if ps is None and crear:
        ps = ProductoSucursal(id_sucursal=id_sucursal, id_producto=id_producto, stock=0)
        db.add(ps)
        db.flush()
    return ps


def tiene_movimientos(db: Session, id_sucursal: int, id_producto: str) -> bool:
    return bool(
        db.scalar(
            select(MovimientoStock.id_movimiento)
            .where(MovimientoStock.id_sucursal == id_sucursal, MovimientoStock.id_producto == id_producto)
            .limit(1)
        )
    )


def aplicar(
    db: Session,
    id_sucursal: int,
    id_producto: str,
    tipo: TipoMovimiento,
    delta: int,
    id_usuario: int | None,
    *,
    motivo=None,
    observacion=None,
    documento=None,
    id_carga=None,
    id_venta=None,
    permitir_negativo: bool = False,
) -> MovimientoStock:
    """Aplica un movimiento (sin commit). El llamador decide la transacción."""
    ps = item(db, id_sucursal, id_producto, crear=True)
    if ps.stock + delta < 0 and not permitir_negativo:
        nombre = db.get(Producto, id_producto).nombre
        raise ConflictoRegla(f"{nombre}: no se pueden descontar {-delta} unidades (stock actual {ps.stock})")
    ps.stock += delta
    mov = MovimientoStock(
        id_sucursal=id_sucursal,
        id_producto=id_producto,
        tipo=tipo,
        cantidad=delta,
        saldo=ps.stock,
        motivo=motivo,
        observacion=observacion,
        documento_referencia=documento,
        id_carga=id_carga,
        id_usuario=id_usuario,
        id_venta=id_venta,
    )
    db.add(mov)
    return mov


def registrar_ajuste(
    db: Session,
    id_sucursal: int,
    tipo: TipoMovimiento,
    items: list[tuple[str, int]],
    id_usuario: int,
    motivo: MotivoAjuste | None = None,
    observacion: str | None = None,
    documento: str | None = None,
) -> list[MovimientoStock]:
    """Asignación inicial, incremento o decremento manual. Todo o nada."""
    sucursales.obtener(db, id_sucursal)
    if tipo not in TIPOS_MANUALES:
        raise DatoInvalido("Tipo de movimiento no permitido para ajuste manual")
    observacion = (observacion or "").strip() or None
    if tipo == TipoMovimiento.decremento and motivo not in MOTIVOS_DECREMENTO:
        raise DatoInvalido(
            "Un decremento requiere motivo: merma, daño, pérdida, devolución a bodega, corrección de conteo u otro"
        )
    if motivo == MotivoAjuste.otro and not observacion:
        raise DatoInvalido("El motivo 'otro' requiere una observación")
    if not items:
        raise DatoInvalido("Indique al menos un producto")
    ids = [i for i, _ in items]
    if len(set(ids)) != len(ids):
        raise DatoInvalido("Hay productos repetidos en el ajuste")
    movimientos = []
    try:
        for id_producto, cantidad in items:
            producto = db.get(Producto, id_producto)
            if not producto:
                raise NoEncontrado(f"Producto {id_producto} no encontrado")
            if tipo == TipoMovimiento.asignacion_inicial and tiene_movimientos(db, id_sucursal, id_producto):
                raise ConflictoRegla(f"{producto.nombre} ya tiene stock asignado en esta sucursal; use un incremento")
            delta = -cantidad if tipo == TipoMovimiento.decremento else cantidad
            movimientos.append(
                aplicar(
                    db,
                    id_sucursal,
                    id_producto,
                    tipo,
                    delta,
                    id_usuario,
                    motivo=motivo,
                    observacion=observacion,
                    documento=documento,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return movimientos


def listar_movimientos(db: Session, id_sucursal: int, id_producto=None, tipo=None, limite: int = 200):
    stmt = (
        select(MovimientoStock)
        .options(selectinload(MovimientoStock.producto), selectinload(MovimientoStock.usuario))
        .where(MovimientoStock.id_sucursal == id_sucursal)
        .order_by(MovimientoStock.id_movimiento.desc())
        .limit(limite)
    )
    if id_producto:
        stmt = stmt.where(MovimientoStock.id_producto == id_producto)
    if tipo:
        stmt = stmt.where(MovimientoStock.tipo == tipo)
    return list(db.scalars(stmt))


def descontar_por_venta(db: Session, venta: Venta, permitir_sin_stock: bool) -> list[str]:
    """Descuenta el stock de la venta. Devuelve los productos vendidos sin stock suficiente en sistema."""
    sin_stock = []
    for d in venta.detalles:
        ps = item(db, venta.id_sucursal, d.id_producto, crear=True)
        db.refresh(ps)  # lectura fresca: otra caja pudo vender entre medio
        if ps.stock < d.cantidad:
            if not permitir_sin_stock:
                raise ConflictoRegla(f"Stock insuficiente para: {d.producto.nombre} (quedan {ps.stock})")
            sin_stock.append(f"{d.producto.nombre} (sistema {ps.stock}, vendidas {d.cantidad})")
            d.sin_stock_sistema = True
        aplicar(
            db,
            venta.id_sucursal,
            d.id_producto,
            TipoMovimiento.venta,
            -d.cantidad,
            venta.id_usuario,
            id_venta=venta.id_venta,
            permitir_negativo=True,
        )
    return sin_stock


def reponer_por_anulacion(db: Session, venta: Venta, id_usuario: int, motivo: str) -> None:
    """Revierte los movimientos de la venta (los productos vuelven al stock)."""
    for d in venta.detalles:
        aplicar(
            db,
            venta.id_sucursal,
            d.id_producto,
            TipoMovimiento.anulacion_venta,
            d.cantidad,
            id_usuario,
            observacion=motivo,
            id_venta=venta.id_venta,
            permitir_negativo=True,
        )
