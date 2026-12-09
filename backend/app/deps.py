"""Dependencias de FastAPI: sesión de base de datos y usuario autenticado por rol."""

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import EstadoSucursal, Perfil, Sucursal, Terminal, Usuario
from app.security import leer_token

DB = Annotated[Session, Depends(get_db)]
_bearer = HTTPBearer(auto_error=False)


def _no_autorizado(msg: str = "Sesión inválida o expirada") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, msg, headers={"WWW-Authenticate": "Bearer"})


def _payload(cred: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> dict:
    if cred is None:
        raise _no_autorizado("Debe iniciar sesión")
    try:
        return leer_token(cred.credentials)
    except jwt.InvalidTokenError as exc:
        raise _no_autorizado() from exc


Payload = Annotated[dict, Depends(_payload)]


def admin_actual(db: DB, p: Payload) -> Usuario:
    if p.get("rol") != Perfil.administrador.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Requiere perfil administrador")
    u = db.get(Usuario, int(p["sub"]))
    if not u or not u.activo or u.perfil != Perfil.administrador:
        raise _no_autorizado()
    return u


def cajero_base(db: DB, p: Payload) -> Usuario:
    """Cajero autenticado (aún sin caja elegida)."""
    if p.get("rol") != Perfil.cajero.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Requiere sesión de cajero")
    u = db.get(Usuario, int(p["sub"]))
    if not u or not u.activo or u.perfil != Perfil.cajero:
        raise _no_autorizado()
    return u


@dataclass
class SesionCaja:
    usuario: Usuario
    terminal: Terminal
    sucursal: Sucursal


def cajero_actual(db: DB, p: Payload, usuario: Annotated[Usuario, Depends(cajero_base)]) -> SesionCaja:
    """Cajero con sucursal y caja elegidas."""
    if not p.get("terminal"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Seleccione sucursal y caja")
    terminal = db.get(Terminal, int(p["terminal"]))
    if not terminal or not terminal.activo:
        raise _no_autorizado("La caja ya no está disponible")
    sucursal = db.get(Sucursal, terminal.id_sucursal)
    if sucursal.estado != EstadoSucursal.activa:
        raise _no_autorizado("La sucursal está cerrada")
    return SesionCaja(usuario, terminal, sucursal)


Admin = Annotated[Usuario, Depends(admin_actual)]
CajeroBase = Annotated[Usuario, Depends(cajero_base)]
Cajero = Annotated[SesionCaja, Depends(cajero_actual)]
