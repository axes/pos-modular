from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import EstadoSucursal, EstadoTurno, Sucursal, Terminal, TipoSucursal, TipoTerminal, Turno


def obtener(db: Session, id_sucursal: int) -> Sucursal:
    s = db.get(Sucursal, id_sucursal)
    if not s:
        raise NoEncontrado("Sucursal no encontrada")
    return s


def _validar_fechas(inicio: date | None, fin: date | None) -> None:
    if inicio and fin and fin < inicio:
        raise DatoInvalido("La fecha de término no puede ser anterior a la de inicio")


def crear(db: Session, nombre: str, tipo: TipoSucursal, direccion=None, fecha_inicio=None, fecha_fin=None):
    _validar_fechas(fecha_inicio, fecha_fin)
    s = Sucursal(nombre=nombre.strip(), tipo=tipo, direccion=direccion, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)
    db.add(s)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("Ya existe una sucursal con ese nombre") from exc
    return s


def listar(db: Session, estado: EstadoSucursal | None = None) -> list[Sucursal]:
    stmt = select(Sucursal).order_by(Sucursal.id_sucursal.desc())
    if estado:
        stmt = stmt.where(Sucursal.estado == estado)
    return list(db.scalars(stmt))


def actualizar(db: Session, id_sucursal: int, cambios: dict) -> Sucursal:
    s = obtener(db, id_sucursal)
    if "estado" in cambios and cambios["estado"] == EstadoSucursal.cerrada and s.estado != EstadoSucursal.cerrada:
        abiertos = db.scalar(
            select(func.count())
            .select_from(Turno)
            .where(Turno.id_sucursal == id_sucursal, Turno.estado == EstadoTurno.abierto)
        )
        if abiertos:
            raise ConflictoRegla(f"No se puede cerrar la sucursal: hay {abiertos} turno(s) abierto(s)")
    for k, v in cambios.items():
        setattr(s, k, v.strip() if isinstance(v, str) and k == "nombre" else v)
    _validar_fechas(s.fecha_inicio, s.fecha_fin)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("Ya existe una sucursal con ese nombre") from exc
    return s


def crear_terminal(db: Session, id_sucursal: int, nombre: str, tipo: TipoTerminal) -> Terminal:
    obtener(db, id_sucursal)
    t = Terminal(id_sucursal=id_sucursal, nombre=nombre.strip(), tipo=tipo)
    db.add(t)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("Ya existe un terminal con ese nombre en la sucursal") from exc
    return t


def listar_terminales(db: Session, id_sucursal: int | None = None, solo_activos: bool = False) -> list[Terminal]:
    stmt = select(Terminal).join(Sucursal).order_by(Terminal.id_sucursal, Terminal.id_terminal)
    if id_sucursal is not None:
        stmt = stmt.where(Terminal.id_sucursal == id_sucursal)
    if solo_activos:
        stmt = stmt.where(Terminal.activo.is_(True), Sucursal.estado == EstadoSucursal.activa)
    return list(db.scalars(stmt))


def actualizar_terminal(db: Session, id_terminal: int, cambios: dict) -> Terminal:
    t = db.get(Terminal, id_terminal)
    if not t:
        raise NoEncontrado("Terminal no encontrado")
    for k, v in cambios.items():
        setattr(t, k, v)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("Ya existe un terminal con ese nombre en la sucursal") from exc
    return t
