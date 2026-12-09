"""Hash de contraseñas/PIN (PBKDF2, biblioteca estándar) y tokens JWT."""

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt

from app.config import settings

_ITERACIONES = 240_000
_ALGORITMO = "HS256"
BACKEND_DIR = Path(__file__).resolve().parent.parent


def hash_secreto(secreto: str) -> str:
    sal = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", secreto.encode(), sal, _ITERACIONES)
    return f"pbkdf2_sha256${_ITERACIONES}${base64.b64encode(sal).decode()}${base64.b64encode(dk).decode()}"


def verificar_secreto(secreto: str, almacenado: str | None) -> bool:
    if not almacenado:
        return False
    try:
        _, it, sal, dk = almacenado.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", secreto.encode(), base64.b64decode(sal), int(it))
        return hmac.compare_digest(calc, base64.b64decode(dk))
    except (ValueError, TypeError):
        return False


def _clave_jwt() -> str:
    """Usa POS_JWT_SECRET; si no existe, genera uno persistente para que los tokens sobrevivan reinicios."""
    if settings.jwt_secret:
        return settings.jwt_secret
    ruta = Path(settings.secret_file)
    if not ruta.is_absolute():
        ruta = BACKEND_DIR / ruta
    if ruta.is_file():
        return ruta.read_text().strip()
    clave = secrets.token_urlsafe(48)
    ruta.write_text(clave)
    try:
        ruta.chmod(0o600)
    except OSError:
        pass
    return clave


_CLAVE: str | None = None


def clave_jwt() -> str:
    global _CLAVE
    if _CLAVE is None:
        _CLAVE = _clave_jwt()
    return _CLAVE


def crear_token(datos: dict, horas: int) -> str:
    ahora = datetime.now(timezone.utc)
    carga = {**datos, "iat": ahora, "exp": ahora + timedelta(hours=horas)}
    return jwt.encode(carga, clave_jwt(), algorithm=_ALGORITMO)


def leer_token(token: str) -> dict:
    """Lanza jwt.InvalidTokenError si el token es inválido o expiró."""
    return jwt.decode(token, clave_jwt(), algorithms=[_ALGORITMO])
