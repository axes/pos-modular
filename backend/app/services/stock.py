"""Stock por sucursal. Todo cambio queda en MovimientoStock con usuario, motivo y saldo resultante."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import (
    MotivoAjuste,
    MovimientoStock,
    Producto,
    StockSucursal,
    TipoMovimiento,
    Venta,
)
from app.services import sucursales
from app.services.productos import catalogo_sucursal

TIPOS_MANUALES = (TipoMovimiento.asignacion_inicial, TipoMovimiento.incremento, TipoMovimiento.decremento)
MOTIVOS_DECREMENTO = (
    MotivoAjuste.merma,
    MotivoAjuste.dano,
    MotivoAjuste.perdida,
    MotivoAjuste.devolucion_bodega,
    MotivoAjuste.correccion_conteo,
    MotivoAjuste.otro,
)


def stock_sucursal(db: Session, id_sucursal: int, q=None, categoria=None) -> list[dict]:
    sucursales.obtener(db, id_sucursal)
    return catalogo_sucursal(db, id_sucursal, q, categoria)


def _fila(db: Session, id_sucursal: int, id_producto: str) -> StockSucursal:
    fila = db.get(StockSucursal, (id_sucursal, id_producto))
    if not fila:
        fila = StockSucursal(id_sucursal=id_sucursal, id_producto=id_producto, cantidad=0)
        db.add(fila)
        db.flush()
    return fila


def registrar_ajuste(
    db: Session,
    id_sucursal: int,
    tipo: TipoMovimiento,
    items: list[tuple[str, int]],
    id_usuario: int,
    motivo: MotivoAjuste | None = None,
    observacion: str | None = None,
) -> list[MovimientoStock]:
    """Asignación inicial, incremento o decremento manual. Todo o nada."""
    sucursales.obtener(db, id_sucursal)
    if tipo not in TIPOS_MANUALES:
        raise DatoInvalido("Tipo de movimiento no permitido para ajuste manual")
    observacion = (observacion or "").strip() or None
    if tipo == TipoMovimiento.decremento:
        if motivo not in MOTIVOS_DECREMENTO:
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
            if tipo == TipoMovimiento.asignacion_inicial:
                previo = db.scalar(
                    select(MovimientoStock.id_movimiento)
                    .where(MovimientoStock.id_sucursal == id_sucursal, MovimientoStock.id_producto == id_producto)
                    .limit(1)
                )
                if previo:
                    raise ConflictoRegla(
                        f"{producto.nombre} ya tiene stock asignado en esta sucursal; use un incremento"
                    )
            fila = _fila(db, id_sucursal, id_producto)
            delta = -cantidad if tipo == TipoMovimiento.decremento else cantidad
            if fila.cantidad + delta < 0:
                raise ConflictoRegla(
                    f"{producto.nombre}: no se pueden descontar {cantidad} unidades (stock actual {fila.cantidad})"
                )
            fila.cantidad += delta
            mov = MovimientoStock(
                id_sucursal=id_sucursal,
                id_producto=id_producto,
                tipo=tipo,
                cantidad=delta,
                saldo=fila.cantidad,
                motivo=motivo,
                observacion=observacion,
                id_usuario=id_usuario,
            )
            db.add(mov)
            movimientos.append(mov)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return movimientos


def listar_movimientos(
    db: Session,
    id_sucursal: int,
    id_producto: str | None = None,
    tipo: TipoMovimiento | None = None,
    limite: int = 200,
) -> list[MovimientoStock]:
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


def descontar_por_venta(db: Session, venta: Venta) -> None:
    """Descuenta de forma atómica; si alguna línea no alcanza, no descuenta nada (el llamador hace rollback)."""
    faltantes = []
    for d in venta.detalles:
        res = db.execute(
            update(StockSucursal)
            .where(
                StockSucursal.id_sucursal == venta.id_sucursal,
                StockSucursal.id_producto == d.id_producto,
                StockSucursal.cantidad >= d.cantidad,
            )
            .values(cantidad=StockSucursal.cantidad - d.cantidad)
        )
        if res.rowcount == 0:
            faltantes.append(d.producto.nombre)
            continue
        saldo = db.get(StockSucursal, (venta.id_sucursal, d.id_producto))
        db.refresh(saldo)
        db.add(
            MovimientoStock(
                id_sucursal=venta.id_sucursal,
                id_producto=d.id_producto,
                tipo=TipoMovimiento.venta,
                cantidad=-d.cantidad,
                saldo=saldo.cantidad,
                id_usuario=venta.id_usuario,
                id_venta=venta.id_venta,
            )
        )
    if faltantes:
        raise ConflictoRegla("Stock insuficiente para: " + ", ".join(faltantes))


def reponer_por_anulacion(db: Session, venta: Venta, id_usuario: int, motivo: str) -> None:
    for d in venta.detalles:
        fila = _fila(db, venta.id_sucursal, d.id_producto)
        fila.cantidad += d.cantidad
        db.add(
            MovimientoStock(
                id_sucursal=venta.id_sucursal,
                id_producto=d.id_producto,
                tipo=TipoMovimiento.anulacion_venta,
                cantidad=d.cantidad,
                saldo=fila.cantidad,
                observacion=motivo,
                id_usuario=id_usuario,
                id_venta=venta.id_venta,
            )
        )
