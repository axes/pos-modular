"""Emisión de boleta electrónica con Blueline: 1) obtener folio, 2) generar TED con el detalle.

Las URLs y los datos del emisor vienen del .env. Sin URLs configuradas responde en modo SIMULADO.
"""

import html
from dataclasses import dataclass
from datetime import date

import httpx

from app.config import settings


class ErrorIntegracion(Exception):
    pass


@dataclass
class LineaDTE:
    sku: str
    nombre: str
    cantidad: int
    neto_linea: int
    precio_unitario_neto: str


def simulado() -> bool:
    return not (settings.blueline_url_folio and settings.blueline_url_ted)


def _post(client: httpx.Client, url: str, body: dict) -> dict:
    try:
        r = client.post(url, json=body, timeout=settings.timeout_integraciones)
    except httpx.HTTPError as exc:
        raise ErrorIntegracion(f"Sin conexión con Blueline: {exc.__class__.__name__}") from exc
    if r.status_code >= 400:
        raise ErrorIntegracion(f"Blueline respondió HTTP {r.status_code}: {r.text[:300]}")
    try:
        data = r.json()
    except ValueError as exc:
        raise ErrorIntegracion(f"Respuesta no JSON de Blueline: {r.text[:300]}") from exc
    if str(data.get("codigo")) != "1":
        raise ErrorIntegracion(f"Blueline rechazó la solicitud: {data.get('glosa') or data}")
    return data


def pedir_folio(client: httpx.Client) -> int:
    data = _post(
        client, settings.blueline_url_folio, {"RUTEmisor": settings.dte_rut_emisor, "tipoDTE": settings.dte_tipo}
    )
    try:
        return int(data["folio"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ErrorIntegracion(f"Respuesta de folio sin número: {data}") from exc


def cuerpo_ted(folio: int, fecha: date, lineas: list[LineaDTE], neto: int, iva: int, total: int, correo: str) -> dict:
    s = settings
    return {
        "Detalle": [
            {
                "MontoItem": str(ln.neto_linea),
                "NmbItem": ln.nombre[:80],
                "DscItem": ln.nombre[:1000],
                "NroLinDet": str(i),
                "PrcItem": ln.precio_unitario_neto,
                "QtyItem": str(ln.cantidad),
                "UnmdItem": "UN",
                "VlrCodigo": ln.sku,
            }
            for i, ln in enumerate(lineas, start=1)
        ],
        "Encabezado": {
            "Emisor": {
                "Acteco": s.dte_acteco,
                "CdgVendedor": s.dte_cdg_vendedor,
                "CiudadOrigen": s.dte_ciudad,
                "CmnaOrigen": s.dte_comuna,
                "CorreoEmisor": s.dte_correo,
                "DirOrigen": s.dte_direccion,
                "GiroEmisor": s.dte_giro,
                "RUTEmisor": s.dte_rut_emisor,
                "RznSocEmisor": s.dte_razon_social,
                "Sucursal": s.dte_sucursal_sii,
            },
            "IdDoc": {
                "FchEmis": fecha.isoformat(),
                "Folio": str(folio),
                "TipoDTE": str(s.dte_tipo),
                "IndServicio": s.dte_ind_servicio,
                "FchVenc": fecha.isoformat(),
            },
            "Receptor": {
                "RUTRecep": s.dte_receptor_rut,
                "RznSocRecep": s.dte_receptor_nombre,
                "GiroRecep": "No informado",
                "DirRecep": "No informado",
                "CmnaRecep": "No informado",
                "CiudadRecep": "No informado",
                "CorreoRecep": correo,
            },
            "Totales": {"MntNeto": str(neto), "MntExe": "0", "IVA": str(iva), "MntTotal": str(total)},
        },
        "RUTEmisor": s.dte_rut_emisor,
        "FormatoImpresion": s.dte_formato_impresion,
    }


def decodificar_ted(xml_escapado: str | None) -> str | None:
    """Blueline devuelve el TED con entidades HTML escapadas dos veces (&amp;lt;TED…)."""
    if not xml_escapado:
        return None
    texto = xml_escapado
    for _ in range(3):
        nuevo = html.unescape(texto)
        if nuevo == texto:
            break
        texto = nuevo
    return texto


def generar_ted(client: httpx.Client, cuerpo: dict) -> dict:
    data = _post(client, settings.blueline_url_ted, cuerpo)
    return {
        "folio": int(data.get("folio") or cuerpo["Encabezado"]["IdDoc"]["Folio"]),
        "url_pdf": data.get("URLPDF"),
        "ted": decodificar_ted(data.get("XMLDTE")),
        "glosa": data.get("glosa"),
    }
