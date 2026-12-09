from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import ConflictoRegla, NoEncontrado
from app.models import Caja, EstadoCaja, EstadoVenta, Usuario, Venta


def obtener_caja(db: Session, id_caja: int) -> Caja:
    caja = db.get(Caja, id_caja)
    if not caja:
        raise NoEncontrado("Caja no encontrada")
    return caja


def abrir_caja(db: Session, terminal: str, id_usuario: int | None = None) -> Caja:
    terminal = terminal.strip()
    abierta = db.scalar(select(Caja).where(Caja.terminal == terminal, Caja.estado == EstadoCaja.abierta))
    if abierta:
        raise ConflictoRegla(f"El terminal '{terminal}' ya tiene una caja abierta (id {abierta.id_caja})")
    if id_usuario is not None and not db.get(Usuario, id_usuario):
        raise NoEncontrado("Usuario no encontrado")
    caja = Caja(terminal=terminal, id_usuario_apertura=id_usuario)
    db.add(caja)
    db.commit()
    return caja


def listar_cajas(db: Session, estado: EstadoCaja | None = None) -> list[Caja]:
    stmt = select(Caja).order_by(Caja.id_caja.desc())
    if estado:
        stmt = stmt.where(Caja.estado == estado)
    return list(db.scalars(stmt))


def resumen_caja(db: Session, id_caja: int) -> dict:
    caja = obtener_caja(db, id_caja)
    filas = db.execute(
        select(Venta.estado, func.count(), func.coalesce(func.sum(Venta.total), 0))
        .where(Venta.id_caja == id_caja)
        .group_by(Venta.estado)
    ).all()
    por_estado = {e.value: 0 for e in EstadoVenta}
    total_pagado = 0
    for estado, n, total in filas:
        por_estado[EstadoVenta(estado).value] = n
        if EstadoVenta(estado) == EstadoVenta.pagada:
            total_pagado = int(total)
    return {**_caja_dict(caja), "ventas_por_estado": por_estado, "total_pagado": total_pagado}


def cerrar_caja(db: Session, id_caja: int) -> Caja:
    caja = obtener_caja(db, id_caja)
    if caja.estado == EstadoCaja.cerrada:
        raise ConflictoRegla("La caja ya está cerrada")
    en_curso = db.scalar(
        select(func.count())
        .select_from(Venta)
        .where(Venta.id_caja == id_caja, Venta.estado.in_([EstadoVenta.abierta, EstadoVenta.pendiente_pago]))
    )
    if en_curso:
        raise ConflictoRegla(f"No se puede cerrar: hay {en_curso} venta(s) en curso. Finalícelas o cancélelas.")
    caja.estado = EstadoCaja.cerrada
    caja.fecha_cierre = datetime.now(timezone.utc)
    db.commit()
    return caja


def _caja_dict(c: Caja) -> dict:
    return {
        "id_caja": c.id_caja,
        "terminal": c.terminal,
        "id_usuario_apertura": c.id_usuario_apertura,
        "fecha_apertura": c.fecha_apertura,
        "fecha_cierre": c.fecha_cierre,
        "estado": c.estado,
    }
