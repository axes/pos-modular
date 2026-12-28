"""Registro de boletas simples en Softland mediante API-Bridges-Write. Sin URL => SIMULADO.

Contrato: axes/API-Bridges, PR #22 (rama cursor/api-bridges-write-boletas-a6cc, commit c44bb0f).

- POST {url}/api/v1/write/{base}/boletas-simples, con base = prueba | devir (cada token sirve para una sola base).
- El usuario de Softland lo pone el servicio a partir del token: no va en el cuerpo.
- Si el folio tipo B ya existe, el servicio no inserta y responde 409 (también ante un reintento).
- El token y el email del cliente nunca se escriben en logs ni en los mensajes de error.
"""

import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

import httpx

from app.config import settings
from app.integraciones.blueline import ErrorIntegracion

RUTA_HEALTH = "/api/v1/write/health"
PREFIJO_TOKEN = "abw_"
MAX_BYTES = 65536
MAX_DIAS = 60

# Errores que el servicio declara reintentables con el mismo cuerpo (o que dependen de que lo vuelvan a habilitar).
CODIGOS_REINTENTABLES = {"SOFTLAND_OCUPADO", "SOFTLAND_NO_DISPONIBLE", "ESCRITURA_DESHABILITADA"}
# Resultados en que la boleta puede estar en Softland: no se reintentan y quedan para revisión.
CODIGOS_REVISAR = {"BOLETA_FOLIO_EXISTE", "RESPUESTA_INESPERADA"}


class ErrorSoftland(ErrorIntegracion):
    def __init__(self, mensaje: str, codigo: str, reintentable: bool, request_id: str | None = None):
        super().__init__(mensaje)
        self.codigo = codigo
        self.reintentable = reintentable
        self.request_id = request_id


@dataclass
class Registro:
    base: str
    folio: int
    nro_int: int
    request_id: str | None


def simulado() -> bool:
    return not settings.softland_write_url


def url(ruta: str) -> str:
    return settings.softland_write_url.rstrip("/") + ruta


def ruta_boletas(base: str | None = None) -> str:
    return f"/api/v1/write/{base or settings.softland_base}/boletas-simples"


_EMAIL = re.compile(r"[^\s@\"'<>(){}\[\],;:]+@[^\s@\"'<>(){}\[\],;:]+")
_TOKEN = re.compile(r"abw_[A-Za-z0-9_\-\.]+")


def limpiar(texto: str, largo: int = 300) -> str:
    """Quita emails y tokens de un texto antes de guardarlo o registrarlo."""
    texto = _EMAIL.sub("[email]", texto or "")
    if settings.softland_token:
        texto = texto.replace(settings.softland_token, "[token]")
    return _TOKEN.sub("[token]", texto)[:largo]


# --- Validación local del cuerpo (mismas reglas que el servicio) -------------------------

_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAMPOS = (
    "folio", "fecha", "cod_bodega", "cod_aux", "cod_vendedor", "oc_numero", "email_cliente",
    "neto_afecto", "iva", "total", "sub_total", "productos",
)  # fmt: skip
CAMPOS_PRODUCTO = ("cod_prod", "cantidad", "precio_unitario", "descripcion")


def _redondear(x: Decimal) -> int:
    return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _es_entero(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _decimales_ok(v, maximo: int = 4) -> bool:
    return Decimal(str(v)).as_tuple().exponent >= -maximo


def _texto(errores: list, campo: str, v, maximo: int, espacios_internos: bool = False) -> None:
    if not isinstance(v, str):
        errores.append(f"{campo}: debe ser texto")
        return
    if not v:
        errores.append(f"{campo}: vacío")
    elif v != v.strip():
        errores.append(f"{campo}: tiene espacios al inicio o al final")
    elif _CONTROL.search(v):
        errores.append(f"{campo}: tiene caracteres de control")
    elif not espacios_internos and re.search(r"\s", v):
        errores.append(f"{campo}: no puede tener espacios")
    if len(v) > maximo:
        errores.append(f"{campo}: tiene {len(v)} caracteres (máximo {maximo})")


def _monto(errores: list, campo: str, v) -> None:
    if not _es_entero(v) or not 0 <= v <= 1_000_000_000:
        errores.append(f"{campo}: debe ser un entero en pesos entre 0 y 1.000.000.000")


def hoy() -> date:
    return datetime.now(ZoneInfo(settings.zona_horaria)).date()


def validar(p: dict) -> None:
    """Revisa el cuerpo antes de enviarlo. Un error aquí no se reintenta: hay que corregir el dato."""
    e: list[str] = []
    desconocidos = sorted(set(p) - set(CAMPOS))
    faltan = [c for c in CAMPOS if c not in p]
    if desconocidos:
        e.append(f"campos no permitidos: {', '.join(desconocidos)}")
    if faltan:
        e.append(f"faltan campos: {', '.join(faltan)}")
    if faltan:
        raise ErrorSoftland("Boleta no válida para Softland: " + "; ".join(e), "VALIDACION_LOCAL", False)

    if not _es_entero(p["folio"]) or not 0 < p["folio"] <= 999_999_999_999:
        e.append("folio: debe ser un entero entre 1 y 999.999.999.999")
    f = p["fecha"]
    if not isinstance(f, str) or not _FECHA.match(f):
        e.append("fecha: debe ser AAAA-MM-DD")
    else:
        try:
            d = date.fromisoformat(f)
            dias = (hoy() - d).days
            if dias < 0:
                e.append("fecha: es futura")
            elif dias > MAX_DIAS:
                e.append(f"fecha: tiene {dias} días (máximo {MAX_DIAS}); registrar a mano en Softland")
        except ValueError:
            e.append("fecha: no es una fecha válida")
    _texto(e, "cod_bodega", p["cod_bodega"], 10)
    _texto(e, "cod_aux", p["cod_aux"], 10)
    _texto(e, "cod_vendedor", p["cod_vendedor"], 4)
    _texto(e, "oc_numero", p["oc_numero"], 26)
    em = p["email_cliente"]
    _texto(e, "email_cliente", em, 120)
    if isinstance(em, str):
        _, arroba, dominio = em.partition("@")
        if em.count("@") != 1 or not arroba or "." not in dominio:
            e.append("email_cliente: no tiene el formato usuario@dominio.cl")
    for c in ("neto_afecto", "iva", "total", "sub_total"):
        _monto(e, c, p[c])

    productos = p["productos"]
    if not isinstance(productos, list) or not 1 <= len(productos) <= 40:
        n = len(productos) if isinstance(productos, list) else 0
        e.append(f"productos: tiene {n} líneas (entre 1 y 40); registrar a mano en Softland")
        productos = productos if isinstance(productos, list) else []
    suma_lineas = Decimal(0)
    suma_redondeadas = 0
    for i, ln in enumerate(productos, 1):
        if not isinstance(ln, dict):
            e.append(f"productos[{i}]: debe ser un objeto")
            continue
        extra = sorted(set(ln) - set(CAMPOS_PRODUCTO))
        falta = [c for c in CAMPOS_PRODUCTO if c not in ln]
        if extra or falta:
            e.append(f"productos[{i}]: campos no válidos ({', '.join(extra + falta)})")
            continue
        _texto(e, f"productos[{i}].cod_prod", ln["cod_prod"], 20)
        _texto(e, f"productos[{i}].descripcion", ln["descripcion"], 250, espacios_internos=True)
        q, pu = ln["cantidad"], ln["precio_unitario"]
        numeros_ok = True
        if not isinstance(q, int | float) or isinstance(q, bool) or not 0 < q <= 1_000_000 or not _decimales_ok(q):
            e.append(f"productos[{i}].cantidad: debe ser mayor que 0, máximo 1.000.000 y hasta 4 decimales")
            numeros_ok = False
        if not isinstance(pu, int | float) or isinstance(pu, bool) or pu < 0 or not _decimales_ok(pu):
            e.append(f"productos[{i}].precio_unitario: debe ser neto, mayor o igual a 0 y hasta 4 decimales")
            numeros_ok = False
        if numeros_ok:
            linea = Decimal(str(q)) * Decimal(str(pu))
            suma_lineas += linea
            suma_redondeadas += _redondear(linea)

    # Cuadratura
    if all(_es_entero(p[c]) for c in ("neto_afecto", "iva", "total", "sub_total")):
        neto = p["neto_afecto"]
        if neto + p["iva"] != p["total"]:
            e.append("cuadratura: neto_afecto + iva no es igual a total")
        if p["sub_total"] != neto:
            e.append("cuadratura: sub_total no es igual a neto_afecto")
        if productos and (abs(_redondear(suma_lineas) - neto) > 1 or abs(suma_redondeadas - neto) > 1):
            e.append("cuadratura: la suma de las líneas difiere del neto en más de 1 peso")
        if abs(_redondear(Decimal(neto) * Decimal("0.19")) - p["iva"]) > 1:
            e.append("cuadratura: el IVA difiere del 19 % del neto en más de 1 peso")
    if len(cuerpo(p)) > MAX_BYTES:
        e.append(f"el cuerpo supera {MAX_BYTES} bytes")
    if e:
        raise ErrorSoftland("Boleta no válida para Softland: " + "; ".join(e), "VALIDACION_LOCAL", False)


def cuerpo(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


# --- Llamadas HTTP -----------------------------------------------------------------------


def _token() -> str:
    t = settings.softland_token
    if not t:
        raise ErrorSoftland("Falta el token de API-Bridges-Write (POS_SOFTLAND_TOKEN)", "CONFIG_TOKEN", False)
    if not t.startswith(PREFIJO_TOKEN):
        raise ErrorSoftland("El token configurado no es de escritura (debe empezar con abw_)", "CONFIG_TOKEN", False)
    return t


def _json(r: httpx.Response) -> dict:
    try:
        datos = r.json()
        return datos if isinstance(datos, dict) else {}
    except ValueError:
        return {}


def enviar(client: httpx.Client, payload: dict) -> Registro:
    """Envía la boleta. Devuelve el registro (HTTP 201) o lanza ErrorSoftland con el código del servicio."""
    headers = {"Authorization": f"Bearer {_token()}", "Content-Type": "application/json"}
    try:
        r = client.post(
            url(ruta_boletas()), content=cuerpo(payload), headers=headers, timeout=settings.timeout_integraciones
        )
    except httpx.TimeoutException as exc:
        raise ErrorSoftland(
            "API-Bridges-Write no respondió a tiempo; si la boleta alcanzó a quedar, el reintento responderá 409",
            "SIN_RESPUESTA",
            True,
        ) from exc
    except httpx.HTTPError as exc:
        raise ErrorSoftland(
            f"Sin conexión con API-Bridges-Write: {exc.__class__.__name__}", "SIN_CONEXION", True
        ) from exc

    datos = _json(r)
    request_id = (datos.get("metadata") or {}).get("request_id")
    if r.status_code == 201:
        d = datos.get("data") or {}
        if (
            d.get("tipo") != "B"
            or d.get("folio") != payload["folio"]
            or d.get("base") != settings.softland_base
            or not _es_entero(d.get("nro_int"))
        ):
            raise ErrorSoftland(
                "Respuesta 201 con datos inesperados; revisar en Softland si la boleta quedó registrada",
                "RESPUESTA_INESPERADA",
                False,
                request_id,
            )
        return Registro(d["base"], d["folio"], d["nro_int"], request_id)

    err = datos.get("error") or {}
    codigo = str(err.get("code") or f"HTTP_{r.status_code}")[:40]
    mensaje = limpiar(str(err.get("message") or r.text or ""))
    if r.status_code == 409 and codigo == "BOLETA_FOLIO_EXISTE":
        raise ErrorSoftland(
            "El folio ya existía en Softland y no se insertó de nuevo. Si un intento anterior quedó sin respuesta, "
            "probablemente es este mismo registro: verificar en Softland",
            codigo,
            False,
            request_id,
        )
    reintentable = codigo in CODIGOS_REINTENTABLES or (r.status_code >= 500 and not err)
    raise ErrorSoftland(
        f"API-Bridges-Write respondió HTTP {r.status_code} {codigo}: {mensaje}".rstrip(": "),
        codigo,
        reintentable,
        request_id,
    )


def salud(timeout: float = 3.0) -> dict:
    """GET /health (sin token, sin SQL). Indica si el servicio responde y si la base configurada está habilitada."""
    try:
        r = httpx.get(url(RUTA_HEALTH), timeout=timeout)
    except httpx.HTTPError:
        return {"estado": "sin_conexion", "detalle": "No responde"}
    datos = _json(r)
    meta = datos.get("metadata") or {}
    if r.status_code != 200 or (datos.get("data") or {}).get("status") != "ok":
        return {"estado": "sin_conexion", "detalle": f"Health respondió HTTP {r.status_code}"}
    base = settings.softland_base
    habilitada = meta.get("prueba_enabled") if base == "prueba" else meta.get("devir_writable")
    if habilitada is not True:
        return {"estado": "sin_conexion", "detalle": f"El servicio responde, pero la base {base} no está habilitada"}
    return {"estado": "ok", "detalle": f"Base {base}"}
