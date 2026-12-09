"""Registro de la venta en Softland mediante la API propia de Devir (Bearer token). Sin URL => SIMULADO."""

import httpx

from app.config import settings
from app.integraciones.blueline import ErrorIntegracion


def simulado() -> bool:
    return not settings.softland_url


def enviar(client: httpx.Client, payload: dict) -> str:
    headers = {"Authorization": f"Bearer {settings.softland_token}"} if settings.softland_token else {}
    try:
        r = client.post(settings.softland_url, json=payload, headers=headers, timeout=settings.timeout_integraciones)
    except httpx.HTTPError as exc:
        raise ErrorIntegracion(f"Sin conexión con Softland: {exc.__class__.__name__}") from exc
    if r.status_code >= 400:
        raise ErrorIntegracion(f"Softland respondió HTTP {r.status_code}: {r.text[:300]}")
    return r.text[:2000]
