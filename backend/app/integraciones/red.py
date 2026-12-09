"""Semáforo de conexiones. Verifica alcanzabilidad por TCP (no consume ni llama a las APIs)."""

import socket
import time
from urllib.parse import urlparse

from app.config import settings

_cache: dict[str, tuple[float, dict]] = {}


def _host_puerto(url_o_host: str) -> tuple[str, int] | None:
    if not url_o_host:
        return None
    if "://" in url_o_host:
        u = urlparse(url_o_host)
        if not u.hostname:
            return None
        return u.hostname, u.port or (443 if u.scheme == "https" else 80)
    host, _, puerto = url_o_host.rpartition(":")
    return (host, int(puerto)) if host and puerto.isdigit() else None


def tcp_ok(url_o_host: str, timeout: float = 3.0) -> tuple[bool, float | None]:
    hp = _host_puerto(url_o_host)
    if not hp:
        return False, None
    inicio = time.monotonic()
    try:
        with socket.create_connection(hp, timeout=timeout):
            return True, round((time.monotonic() - inicio) * 1000)
    except OSError:
        return False, None


def _estado(nombre: str, url: str) -> dict:
    if not url:
        return {"servicio": nombre, "estado": "simulado", "detalle": "Sin URL configurada (modo simulado)"}
    ok, ms = tcp_ok(url)
    return {
        "servicio": nombre,
        "estado": "ok" if ok else "sin_conexion",
        "latencia_ms": ms,
        "detalle": None if ok else "No responde",
    }


def estado_conexiones(forzar: bool = False) -> dict:
    ahora = time.monotonic()
    if not forzar and "todo" in _cache and ahora - _cache["todo"][0] < settings.estado_cache_segundos:
        return _cache["todo"][1]
    resultado = {
        "internet": _estado("internet", settings.internet_host),
        "blueline": _estado("blueline", settings.blueline_url_ted or settings.blueline_url_folio),
        "softland": _estado("softland", settings.softland_url),
        "transbank": {
            "servicio": "transbank",
            "estado": "externo",
            "detalle": "Máquina POS independiente; el código de transacción se ingresa manualmente",
        },
    }
    _cache["todo"] = (ahora, resultado)
    return resultado
