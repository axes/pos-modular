from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictoRegla, NoEncontrado
from app.models import EstadoTurno, EstadoVenta, MedioPago, Turno, Venta


def abierto_del_terminal(db: Session, id_terminal: int) -> Turno | None:
    return db.scalar(select(Turno).where(Turno.id_terminal == id_terminal, Turno.estado == EstadoTurno.abierto))


def abierto_del_usuario(db: Session, id_usuario: int) -> Turno | None:
    return db.scalar(select(Turno).where(Turno.id_usuario == id_usuario, Turno.estado == EstadoTurno.abierto))


def abrir(db: Session, sesion, monto_inicial: int | None) -> Turno:
    """Abre (o retoma) el turno del cajero en su caja. El monto inicial es opcional."""
    actual = abierto_del_terminal(db, sesion.terminal.id_terminal)
    if actual and actual.id_usuario == sesion.usuario.id_usuario:
        if monto_inicial is not None and actual.monto_inicial is None:
            actual.monto_inicial = monto_inicial
            db.commit()
        return actual
    if actual:
        raise ConflictoRegla(f"La caja está en uso por {actual.usuario.nombre}")
    propio = abierto_del_usuario(db, sesion.usuario.id_usuario)
    if propio:
        raise ConflictoRegla(f"Ya tiene un turno abierto en {propio.terminal.nombre}; ciérrelo antes")
    t = Turno(
        id_sucursal=sesion.sucursal.id_sucursal,
        id_terminal=sesion.terminal.id_terminal,
        id_usuario=sesion.usuario.id_usuario,
        monto_inicial=monto_inicial,
    )
    db.add(t)
    db.commit()
    return t


def turno_vigente(db: Session, sesion) -> Turno:
    t = abierto_del_terminal(db, sesion.terminal.id_terminal)
    if not t or t.id_usuario != sesion.usuario.id_usuario:
        raise ConflictoRegla("Debe iniciar la caja (abrir turno) para vender")
    return t


def turno_abierto_por_id(db: Session, id_turno: int | None) -> Turno:
    t = db.get(Turno, id_turno) if id_turno else None
    if not t or t.estado != EstadoTurno.abierto:
        raise ConflictoRegla("El turno de esta venta está cerrado")
    return t


def resumen(db: Session, turno: Turno) -> dict:
    filas = db.execute(
        select(Venta.estado, Venta.medio_pago, func.count(), func.coalesce(func.sum(Venta.total), 0))
        .where(Venta.id_turno == turno.id_turno)
        .group_by(Venta.estado, Venta.medio_pago)
    ).all()
    por_estado = {e.value: 0 for e in EstadoVenta}
    por_medio: dict[str, int] = {}
    total_vendido = 0
    for estado, medio, n, total in filas:
        estado = EstadoVenta(estado)
        por_estado[estado.value] += n
        if estado == EstadoVenta.pagada:
            total_vendido += int(total)
            clave = MedioPago(medio).value
            por_medio[clave] = por_medio.get(clave, 0) + int(total)
    esperado = None if turno.monto_inicial is None else turno.monto_inicial + por_medio.get("efectivo", 0)
    diferencia = None
    if turno.monto_contado is not None:
        diferencia = turno.monto_contado - (esperado if esperado is not None else por_medio.get("efectivo", 0))
    return {
        "id_turno": turno.id_turno,
        "id_sucursal": turno.id_sucursal,
        "id_terminal": turno.id_terminal,
        "terminal": turno.terminal.nombre,
        "id_usuario": turno.id_usuario,
        "cajero": turno.usuario.nombre,
        "apertura": turno.apertura,
        "cierre": turno.cierre,
        "estado": turno.estado,
        "monto_inicial": turno.monto_inicial,
        "ventas_por_estado": por_estado,
        "total_vendido": total_vendido,
        "total_por_medio": por_medio,
        "efectivo_esperado": esperado,
        "monto_contado": turno.monto_contado,
        "diferencia": diferencia,
    }


def cerrar(db: Session, sesion, monto_contado: int | None) -> dict:
    t = turno_vigente(db, sesion)
    en_curso = db.scalar(
        select(func.count()).select_from(Venta).where(Venta.id_turno == t.id_turno, Venta.estado == EstadoVenta.abierta)
    )
    if en_curso:
        raise ConflictoRegla(f"No se puede cerrar: hay {en_curso} venta(s) en curso. Cobre o cancele.")
    t.estado = EstadoTurno.cerrado
    t.cierre = datetime.now(timezone.utc)
    t.monto_contado = monto_contado
    db.commit()
    return resumen(db, t)


def obtener(db: Session, id_turno: int) -> Turno:
    t = db.scalar(
        select(Turno)
        .options(selectinload(Turno.terminal), selectinload(Turno.usuario))
        .where(Turno.id_turno == id_turno)
    )
    if not t:
        raise NoEncontrado("Turno no encontrado")
    return t


def listar(db: Session, id_sucursal: int | None = None, estado: EstadoTurno | None = None) -> list[Turno]:
    stmt = (
        select(Turno).options(selectinload(Turno.terminal), selectinload(Turno.usuario)).order_by(Turno.id_turno.desc())
    )
    if id_sucursal is not None:
        stmt = stmt.where(Turno.id_sucursal == id_sucursal)
    if estado:
        stmt = stmt.where(Turno.estado == estado)
    return list(db.scalars(stmt))
