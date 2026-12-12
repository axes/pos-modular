"""Inicio de sesión y autorizaciones.

- Administrador: usuario + contraseña (ruta /admin).
- Cajero: usuario + PIN de 4 dígitos; luego elige sucursal y caja.
- Autorización de descuentos: usuario administrador + su PIN de autorización vigente (vence y debe rotarse).
"""

import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.errors import AutorizacionRechazada, ConflictoRegla, ErrorDominio, NoAutorizado
from app.models import EstadoSucursal, Perfil, Sucursal, Terminal, TipoTerminal, Usuario
from app.security import crear_token, hash_secreto, verificar_secreto
from app.services import turnos

MAX_INTENTOS = 5
BLOQUEO_SEGUNDOS = 300
_fallos: dict[str, list[float]] = {}


def _verificar_bloqueo(clave: str, error: type[ErrorDominio] = NoAutorizado) -> None:
    ahora = time.monotonic()
    recientes = [t for t in _fallos.get(clave, []) if ahora - t < BLOQUEO_SEGUNDOS]
    _fallos[clave] = recientes
    if len(recientes) >= MAX_INTENTOS:
        raise error("Demasiados intentos fallidos. Espere unos minutos e intente nuevamente.")


def _fallo(clave: str) -> None:
    _fallos.setdefault(clave, []).append(time.monotonic())


def reiniciar_bloqueos() -> None:
    _fallos.clear()


def _usuario(db: Session, username: str) -> Usuario | None:
    return db.scalar(select(Usuario).where(Usuario.username == username.strip().lower()))


def login_admin(db: Session, username: str, password: str) -> dict:
    clave = f"admin:{username.lower()}"
    _verificar_bloqueo(clave)
    u = _usuario(db, username)
    if not u or not u.activo or u.perfil != Perfil.administrador or not verificar_secreto(password, u.password_hash):
        _fallo(clave)
        raise NoAutorizado("Usuario o contraseña incorrectos")
    _fallos.pop(clave, None)
    token = crear_token({"sub": str(u.id_usuario), "rol": Perfil.administrador.value}, settings.horas_token_admin)
    return {"token": token, "usuario": u}


def login_cajero(db: Session, username: str, pin: str) -> dict:
    clave = f"caja:{username.lower()}"
    _verificar_bloqueo(clave)
    u = _usuario(db, username)
    if not u or not u.activo or u.perfil != Perfil.cajero or not verificar_secreto(pin, u.pin_hash):
        _fallo(clave)
        raise NoAutorizado("Usuario o PIN incorrectos")
    _fallos.pop(clave, None)
    token = crear_token({"sub": str(u.id_usuario), "rol": Perfil.cajero.value}, settings.horas_token_cajero)
    return {"token": token, "usuario": u}


def opciones_caja(db: Session, usuario: Usuario) -> dict:
    """Sucursales activas con sus cajas y si están libres, para que el cajero elija dónde trabajar."""
    propio = turnos.abierto_del_usuario(db, usuario.id_usuario)
    sucursales = []
    for s in db.scalars(select(Sucursal).where(Sucursal.estado == EstadoSucursal.activa).order_by(Sucursal.nombre)):
        cajas = []
        for t in db.scalars(
            select(Terminal)
            .where(Terminal.id_sucursal == s.id_sucursal, Terminal.activo.is_(True), Terminal.tipo == TipoTerminal.caja)
            .order_by(Terminal.nombre)
        ):
            ocupado = turnos.abierto_del_terminal(db, t.id_terminal)
            cajas.append(
                {
                    "id_terminal": t.id_terminal,
                    "nombre": t.nombre,
                    "en_uso_por": ocupado.usuario.nombre
                    if ocupado and ocupado.id_usuario != usuario.id_usuario
                    else None,
                    "mi_turno_abierto": bool(ocupado and ocupado.id_usuario == usuario.id_usuario),
                }
            )
        sucursales.append({"id_sucursal": s.id_sucursal, "nombre": s.nombre, "tipo": s.tipo, "cajas": cajas})
    return {
        "sucursales": sucursales,
        "turno_abierto": None if not propio else {"id_terminal": propio.id_terminal, "id_sucursal": propio.id_sucursal},
    }


def seleccionar_caja(db: Session, usuario: Usuario, id_terminal: int) -> dict:
    terminal = db.get(Terminal, id_terminal)
    if not terminal or not terminal.activo or terminal.tipo != TipoTerminal.caja:
        raise ConflictoRegla("Caja no disponible")
    sucursal = db.get(Sucursal, terminal.id_sucursal)
    if sucursal.estado != EstadoSucursal.activa:
        raise ConflictoRegla("La sucursal está cerrada")
    ocupado = turnos.abierto_del_terminal(db, id_terminal)
    if ocupado and ocupado.id_usuario != usuario.id_usuario:
        raise ConflictoRegla(f"La caja está en uso por {ocupado.usuario.nombre}")
    propio = turnos.abierto_del_usuario(db, usuario.id_usuario)
    if propio and propio.id_terminal != id_terminal:
        raise ConflictoRegla(
            f"Ya tiene un turno abierto en {propio.terminal.nombre} ({propio.terminal.sucursal.nombre})"
        )
    token = crear_token(
        {"sub": str(usuario.id_usuario), "rol": Perfil.cajero.value, "terminal": id_terminal},
        settings.horas_token_cajero,
    )
    return {
        "token": token,
        "usuario": usuario,
        "terminal": terminal,
        "sucursal": sucursal,
        "turno_abierto": bool(propio),
    }


# --- PIN de autorización del administrador -------------------------------------------


def definir_pin_autorizacion(db: Session, admin: Usuario, pin: str, horas: int | None) -> datetime:
    horas = horas or settings.horas_pin_autorizacion
    if verificar_secreto(pin, admin.pin_autorizacion_hash):
        raise ConflictoRegla("Use un PIN distinto al anterior")
    admin.pin_autorizacion_hash = hash_secreto(pin)
    admin.pin_autorizacion_vence = datetime.now(timezone.utc) + timedelta(hours=horas)
    db.commit()
    return admin.pin_autorizacion_vence


def verificar_autorizacion(db: Session, username: str, pin: str) -> Usuario:
    clave = f"autoriza:{username.lower()}"
    _verificar_bloqueo(clave, AutorizacionRechazada)
    u = _usuario(db, username)
    ok = (
        u is not None
        and u.activo
        and u.perfil == Perfil.administrador
        and u.pin_autorizacion_vence is not None
        and u.pin_autorizacion_vence > datetime.now(timezone.utc)
        and verificar_secreto(pin, u.pin_autorizacion_hash)
    )
    if not ok:
        _fallo(clave)
        if (
            u
            and u.perfil == Perfil.administrador
            and u.pin_autorizacion_vence
            and u.pin_autorizacion_vence <= datetime.now(timezone.utc)
        ):
            raise AutorizacionRechazada("El PIN de autorización venció; el administrador debe definir uno nuevo")
        raise AutorizacionRechazada("Autorización rechazada: usuario o PIN de administrador incorrectos")
    _fallos.pop(clave, None)
    return u
