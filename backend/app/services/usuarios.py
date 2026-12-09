import re

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import Perfil, Usuario
from app.security import hash_secreto

PIN_CAJERO = re.compile(r"^\d{4}$")
PIN_AUTORIZACION = re.compile(r"^\d{4,6}$")


def _validar(perfil: Perfil, password: str | None, pin: str | None) -> None:
    if perfil == Perfil.administrador:
        if not password or len(password) < 8:
            raise DatoInvalido("La contraseña del administrador debe tener al menos 8 caracteres")
    elif not pin or not PIN_CAJERO.match(pin):
        raise DatoInvalido("El PIN del cajero debe tener 4 dígitos")


def crear(db: Session, username: str, nombre: str, perfil: Perfil, password=None, pin=None) -> Usuario:
    _validar(perfil, password, pin)
    u = Usuario(username=username.strip().lower(), nombre=nombre.strip(), perfil=perfil)
    if perfil == Perfil.administrador:
        u.password_hash = hash_secreto(password)
    else:
        u.pin_hash = hash_secreto(pin)
    db.add(u)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("El nombre de usuario ya existe") from exc
    return u


def listar(db: Session, perfil: Perfil | None = None) -> list[Usuario]:
    stmt = select(Usuario).order_by(Usuario.id_usuario)
    if perfil:
        stmt = stmt.where(Usuario.perfil == perfil)
    return list(db.scalars(stmt))


def actualizar(db: Session, id_usuario: int, cambios: dict, admin: Usuario) -> Usuario:
    u = db.get(Usuario, id_usuario)
    if not u:
        raise NoEncontrado("Usuario no encontrado")
    if u.id_usuario == admin.id_usuario and cambios.get("activo") is False:
        raise ConflictoRegla("No puede desactivar su propia cuenta")
    if cambios.get("password") is not None or cambios.get("pin") is not None:
        _validar(u.perfil, cambios.get("password"), cambios.get("pin"))
        if u.perfil == Perfil.administrador:
            u.password_hash = hash_secreto(cambios["password"])
        else:
            u.pin_hash = hash_secreto(cambios["pin"])
    if cambios.get("nombre"):
        u.nombre = cambios["nombre"].strip()
    if cambios.get("activo") is not None:
        u.activo = cambios["activo"]
    db.commit()
    return u
