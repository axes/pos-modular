from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import (
    EstadoSucursal,
    EstadoTurno,
    ProductoSucursal,
    Sucursal,
    Terminal,
    TipoTerminal,
    Turno,
)


def obtener(db: Session, id_sucursal: int) -> Sucursal:
    s = db.get(Sucursal, id_sucursal)
    if not s:
        raise NoEncontrado("Sucursal no encontrada")
    return s


def _validar_fechas(inicio: date | None, fin: date | None) -> None:
    if inicio and fin and fin < inicio:
        raise DatoInvalido("La fecha de término no puede ser anterior a la de inicio")


def _commit_nombre(db: Session, msg="Ya existe una sucursal con ese nombre") -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla(msg) from exc


def crear(db: Session, datos: dict, copiar_de: int | None = None) -> Sucursal:
    """Crea la sucursal. Con copiar_de copia surtido y precios, terminales y parámetros (el stock parte en 0)."""
    _validar_fechas(datos.get("fecha_inicio"), datos.get("fecha_fin"))
    origen = obtener(db, copiar_de) if copiar_de else None
    datos = {**datos, "nombre": datos["nombre"].strip()}
    if origen:
        for campo in ("erp_cod_bodega", "erp_cod_vendedor", "erp_cod_aux", "permitir_venta_sin_stock", "tipo"):
            if datos.get(campo) is None:
                datos[campo] = getattr(origen, campo)
    s = Sucursal(**{k: v for k, v in datos.items() if v is not None}, id_sucursal_origen=copiar_de)
    db.add(s)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("Ya existe una sucursal con ese nombre") from exc
    if origen:
        for ps in db.scalars(select(ProductoSucursal).where(ProductoSucursal.id_sucursal == origen.id_sucursal)):
            db.add(
                ProductoSucursal(
                    id_sucursal=s.id_sucursal,
                    id_producto=ps.id_producto,
                    stock=0,
                    precio_normal=ps.precio_normal,
                    precio_evento=ps.precio_evento,
                    visible=ps.visible,
                )
            )
        for t in db.scalars(
            select(Terminal).where(Terminal.id_sucursal == origen.id_sucursal, Terminal.activo.is_(True))
        ):
            db.add(Terminal(id_sucursal=s.id_sucursal, nombre=t.nombre, tipo=t.tipo))
    _commit_nombre(db)
    return s


def listar(db: Session, estado: EstadoSucursal | None = None) -> list[Sucursal]:
    stmt = select(Sucursal).order_by(Sucursal.id_sucursal.desc())
    if estado:
        stmt = stmt.where(Sucursal.estado == estado)
    return list(db.scalars(stmt))


def actualizar(db: Session, id_sucursal: int, cambios: dict) -> Sucursal:
    s = obtener(db, id_sucursal)
    if cambios.get("estado") == EstadoSucursal.cerrada and s.estado != EstadoSucursal.cerrada:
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
    _commit_nombre(db)
    return s


def crear_terminal(db: Session, id_sucursal: int, nombre: str, tipo: TipoTerminal) -> Terminal:
    obtener(db, id_sucursal)
    t = Terminal(id_sucursal=id_sucursal, nombre=nombre.strip(), tipo=tipo)
    db.add(t)
    _commit_nombre(db, "Ya existe un terminal con ese nombre en la sucursal")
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
    _commit_nombre(db, "Ya existe un terminal con ese nombre en la sucursal")
    return t
