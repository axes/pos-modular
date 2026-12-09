"""Inicio de sesión: administrador (usuario + contraseña) y cajero (usuario + PIN + terminal)."""

import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.errors import ConflictoRegla, NoAutorizado
from app.models import EstadoSucursal, Perfil, Sucursal, Terminal, TipoTerminal, Usuario
from app.security import crear_token, verificar_secreto

# Bloqueo simple ante intentos fallidos (en memoria del servidor).
MAX_INTENTOS = 5
BLOQUEO_SEGUNDOS = 300
_fallos: dict[str, list[float]] = {}


def _verificar_bloqueo(username: str) -> None:
    ahora = time.monotonic()
    recientes = [t for t in _fallos.get(username, []) if ahora - t < BLOQUEO_SEGUNDOS]
    _fallos[username] = recientes
    if len(recientes) >= MAX_INTENTOS:
        raise NoAutorizado("Demasiados intentos fallidos. Espere unos minutos e intente nuevamente.")


def _registrar_fallo(username: str) -> None:
    _fallos.setdefault(username, []).append(time.monotonic())


def reiniciar_bloqueos() -> None:
    _fallos.clear()


def _usuario(db: Session, username: str) -> Usuario | None:
    return db.scalar(select(Usuario).where(Usuario.username == username.strip().lower()))


def login_admin(db: Session, username: str, password: str) -> dict:
    clave = f"admin:{username.lower()}"
    _verificar_bloqueo(clave)
    u = _usuario(db, username)
    if not u or not u.activo or u.perfil != Perfil.administrador or not verificar_secreto(password, u.password_hash):
        _registrar_fallo(clave)
        raise NoAutorizado("Usuario o contraseña incorrectos")
    _fallos.pop(clave, None)
    token = crear_token({"sub": str(u.id_usuario), "rol": Perfil.administrador.value}, settings.horas_token_admin)
    return {"token": token, "usuario": u}


def login_cajero(db: Session, username: str, pin: str, id_terminal: int) -> dict:
    clave = f"caja:{username.lower()}"
    _verificar_bloqueo(clave)
    terminal = db.get(Terminal, id_terminal)
    if not terminal or not terminal.activo or terminal.tipo != TipoTerminal.caja:
        raise ConflictoRegla("Terminal no disponible para venta asistida")
    sucursal = db.get(Sucursal, terminal.id_sucursal)
    if sucursal.estado != EstadoSucursal.activa:
        raise ConflictoRegla("La sucursal está cerrada")
    u = _usuario(db, username)
    if not u or not u.activo or u.perfil != Perfil.cajero or not verificar_secreto(pin, u.pin_hash):
        _registrar_fallo(clave)
        raise NoAutorizado("Usuario o PIN incorrectos")
    _fallos.pop(clave, None)
    token = crear_token(
        {"sub": str(u.id_usuario), "rol": Perfil.cajero.value, "terminal": terminal.id_terminal},
        settings.horas_token_cajero,
    )
    return {"token": token, "usuario": u, "terminal": terminal, "sucursal": sucursal}
