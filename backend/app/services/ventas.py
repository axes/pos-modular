"""Reglas de la venta. Precios y totales siempre se calculan en el servidor (CLP enteros)."""

import secrets
from datetime import date, datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import DetalleVenta, EstadoPago, EstadoVenta, Pago, Producto, Usuario, Venta
from app.services import stock as stock_svc
from app.services import turnos
from app.services.productos import obtener_por_sku, stock_de
from app.tiempo import fin_dia_local, inicio_dia_local

MAX_CANTIDAD = 9  # regla heredada del prototipo; ajustable
MEDIOS_PAGO = ("tarjeta", "efectivo")


def numero_venta(id_venta: int) -> str:
    return f"V-{id_venta:06d}"


def _consulta():
    # populate_existing: refresca la venta aunque ya esté en la sesión (expire_on_commit=False).
    return (
        select(Venta)
        .execution_options(populate_existing=True)
        .options(
            selectinload(Venta.detalles).selectinload(DetalleVenta.producto),
            selectinload(Venta.pagos),
            selectinload(Venta.terminal),
            selectinload(Venta.usuario),
        )
    )


def obtener(db: Session, id_venta: int) -> Venta:
    v = db.scalar(_consulta().where(Venta.id_venta == id_venta))
    if not v:
        raise NoEncontrado("Venta no encontrada")
    return v


def obtener_de_cajero(db: Session, sesion, id_venta: int) -> Venta:
    """El cajero solo accede a ventas de su propio terminal."""
    v = obtener(db, id_venta)
    if v.id_terminal != sesion.terminal.id_terminal:
        raise NoEncontrado("Venta no encontrada")
    return v


def crear(db: Session, sesion) -> Venta:
    t = turnos.turno_vigente(db, sesion)
    v = Venta(
        id_sucursal=t.id_sucursal,
        id_terminal=t.id_terminal,
        id_turno=t.id_turno,
        id_usuario=t.id_usuario,
        origen="cajero",
    )
    db.add(v)
    db.commit()
    return obtener(db, v.id_venta)


def listar_turno(db: Session, sesion) -> list[Venta]:
    t = turnos.turno_vigente(db, sesion)
    return list(db.scalars(_consulta().where(Venta.id_turno == t.id_turno).order_by(Venta.id_venta.desc())))


def _editable(v: Venta) -> None:
    if v.estado != EstadoVenta.abierta:
        raise ConflictoRegla(f"La venta está {v.estado.value} y no se puede modificar")


def _recalcular(v: Venta) -> None:
    for d in v.detalles:
        d.subtotal = d.cantidad * d.precio_unitario
    v.total = sum(d.subtotal for d in v.detalles)


def _validar_cantidad(db: Session, v: Venta, producto: Producto, cantidad: int) -> None:
    if cantidad > MAX_CANTIDAD:
        raise ConflictoRegla(f"Máximo {MAX_CANTIDAD} unidades por producto")
    disponible = stock_de(db, v.id_sucursal, producto.id_producto)
    if disponible <= 0:
        raise ConflictoRegla(f"{producto.nombre}: agotado")
    if cantidad > disponible:
        raise ConflictoRegla(f"{producto.nombre}: solo quedan {disponible} unidades")


def agregar_item(db: Session, v: Venta, id_producto: str | None, sku: str | None, cantidad: int = 1) -> Venta:
    """Suma unidades (cada lectura del código de barras agrega una)."""
    _editable(v)
    if bool(id_producto) == bool(sku):
        raise DatoInvalido("Indique id_producto o sku (solo uno)")
    producto = db.get(Producto, id_producto) if id_producto else obtener_por_sku(db, sku)
    if not producto or not producto.activo:
        raise NoEncontrado("Producto no encontrado en el catálogo")
    detalle = next((d for d in v.detalles if d.id_producto == producto.id_producto), None)
    nueva = (detalle.cantidad if detalle else 0) + cantidad
    _validar_cantidad(db, v, producto, nueva)
    if detalle:
        detalle.cantidad = nueva
    else:
        # El precio se congela al agregar el producto a la venta.
        v.detalles.append(DetalleVenta(producto=producto, cantidad=nueva, precio_unitario=producto.precio, subtotal=0))
    _recalcular(v)
    db.commit()
    return obtener(db, v.id_venta)


def fijar_cantidad(db: Session, v: Venta, id_producto: str, cantidad: int) -> Venta:
    _editable(v)
    detalle = next((d for d in v.detalles if d.id_producto == id_producto), None)
    if not detalle:
        raise NoEncontrado("El producto no está en la venta")
    if cantidad == 0:
        v.detalles.remove(detalle)
    else:
        if cantidad > detalle.cantidad:
            _validar_cantidad(db, v, detalle.producto, cantidad)
        detalle.cantidad = cantidad
    _recalcular(v)
    db.commit()
    return obtener(db, v.id_venta)


def cancelar(db: Session, v: Venta) -> Venta:
    if v.estado != EstadoVenta.abierta:
        raise ConflictoRegla(f"La venta está {v.estado.value} y no se puede cancelar")
    v.estado = EstadoVenta.cancelada
    db.commit()
    return obtener(db, v.id_venta)


def pagar(db: Session, v: Venta, medio: str, resultado: str, clave: str | None) -> tuple[Venta, Pago]:
    """Pago SIMULADO. Si es aprobado, valida y descuenta stock en la misma transacción."""
    if medio not in MEDIOS_PAGO:
        raise DatoInvalido("Medio de pago no válido")
    if clave:
        previo = db.scalar(select(Pago).where(Pago.clave_idempotencia == clave))
        if previo:
            if previo.id_venta != v.id_venta:
                raise ConflictoRegla("La clave de idempotencia ya se usó en otra venta")
            return obtener(db, v.id_venta), previo
    _editable(v)
    if not v.detalles:
        raise ConflictoRegla("La venta no tiene productos")
    turnos.turno_vigente_por_id(db, v.id_turno)

    if resultado == "rechazado":
        pago = Pago(
            id_venta=v.id_venta,
            medio=medio,
            monto=v.total,
            estado=EstadoPago.rechazado,
            clave_idempotencia=clave,
            detalle="Rechazo simulado: tarjeta rechazada por el emisor",
        )
        db.add(pago)
        db.commit()
        return obtener(db, v.id_venta), pago

    try:
        stock_svc.descontar_por_venta(db, v)
        pago = Pago(
            id_venta=v.id_venta,
            medio=medio,
            monto=v.total,
            estado=EstadoPago.aprobado,
            clave_idempotencia=clave,
            identificador_externo=f"SIM-{secrets.token_hex(6).upper()}",
            detalle="Pago simulado: sin conexión con Transbank",
        )
        db.add(pago)
        v.estado = EstadoVenta.pagada
        v.medio_pago = medio
        v.fecha_pago = datetime.now(timezone.utc)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return obtener(db, v.id_venta), pago


def anular(db: Session, id_venta: int, motivo: str, admin: Usuario) -> Venta:
    v = obtener(db, id_venta)
    if v.estado != EstadoVenta.pagada:
        raise ConflictoRegla("Solo se pueden anular ventas pagadas")
    motivo = motivo.strip()
    try:
        stock_svc.reponer_por_anulacion(db, v, admin.id_usuario, motivo)
        v.estado = EstadoVenta.anulada
        v.motivo_anulacion = motivo
        v.id_usuario_anulacion = admin.id_usuario
        db.commit()
    except Exception:
        db.rollback()
        raise
    return obtener(db, id_venta)


def _rango(desde: date | None, hasta: date | None):
    """Los días se interpretan en la zona de operación (America/Santiago por defecto)."""
    ini = inicio_dia_local(desde) if desde else None
    fin = fin_dia_local(hasta) if hasta else None
    return ini, fin


def listar(
    db: Session,
    id_sucursal: int | None = None,
    id_turno: int | None = None,
    estado: EstadoVenta | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    limite: int = 500,
) -> list[Venta]:
    stmt = _consulta().order_by(Venta.id_venta.desc()).limit(limite)
    if id_sucursal is not None:
        stmt = stmt.where(Venta.id_sucursal == id_sucursal)
    if id_turno is not None:
        stmt = stmt.where(Venta.id_turno == id_turno)
    if estado:
        stmt = stmt.where(Venta.estado == estado)
    ini, fin = _rango(desde, hasta)
    if ini:
        stmt = stmt.where(Venta.fecha_hora >= ini)
    if fin:
        stmt = stmt.where(Venta.fecha_hora < fin)
    return list(db.scalars(stmt))


def resumen_sucursal(db: Session, id_sucursal: int) -> dict:
    filas = db.execute(
        select(Venta.estado, Venta.medio_pago, func.count(), func.coalesce(func.sum(Venta.total), 0))
        .where(Venta.id_sucursal == id_sucursal)
        .group_by(Venta.estado, Venta.medio_pago)
    ).all()
    por_estado = {e.value: 0 for e in EstadoVenta}
    por_medio: dict[str, int] = {}
    total = 0
    for estado, medio, n, monto in filas:
        estado = EstadoVenta(estado)
        por_estado[estado.value] += n
        if estado == EstadoVenta.pagada:
            total += int(monto)
            por_medio[medio] = por_medio.get(medio, 0) + int(monto)
    unidades = db.scalar(
        select(func.coalesce(func.sum(DetalleVenta.cantidad), 0))
        .join(Venta)
        .where(Venta.id_sucursal == id_sucursal, Venta.estado == EstadoVenta.pagada)
    )
    return {
        "id_sucursal": id_sucursal,
        "ventas_por_estado": por_estado,
        "total_vendido": total,
        "total_por_medio": por_medio,
        "unidades_vendidas": int(unidades),
    }


def venta_a_dict(v: Venta) -> dict:
    ultimo = v.pagos[-1] if v.pagos else None
    return {
        "id_venta": v.id_venta,
        "numero": numero_venta(v.id_venta),
        "fecha_hora": v.fecha_hora,
        "id_sucursal": v.id_sucursal,
        "id_terminal": v.id_terminal,
        "terminal": v.terminal.nombre,
        "id_turno": v.id_turno,
        "id_usuario": v.id_usuario,
        "cajero": v.usuario.nombre if v.usuario else None,
        "origen": v.origen,
        "estado": v.estado,
        "total": v.total,
        "cantidad_items": sum(d.cantidad for d in v.detalles),
        "medio_pago": v.medio_pago,
        "fecha_pago": v.fecha_pago,
        "motivo_anulacion": v.motivo_anulacion,
        "ultimo_pago": None
        if not ultimo
        else {
            "estado": ultimo.estado,
            "medio": ultimo.medio,
            "monto": ultimo.monto,
            "identificador_externo": ultimo.identificador_externo,
            "detalle": ultimo.detalle,
        },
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
