"""Registro de boletas en Softland mediante API-Bridges-Write (contrato del PR #22 de axes/API-Bridges)."""

# ruff: noqa: F811  (srv es una fixture importada)

import logging
from datetime import timedelta

import httpx
import pytest

from app.config import settings
from app.integraciones import red, softland
from app.services import documentos
from tests.conftest import venta_pagada
from tests.test_integraciones import SL, TOKEN, Servidor, srv  # noqa: F401  (fixture del servidor simulado)

EMAIL = "cliente.privado@example.com"


_codigos = iter(range(1, 1000))


def boleta(client, caja_h, items=(("P02", 1), ("P14", 2)), email=EMAIL):
    v = venta_pagada(client, caja_h, items, codigo=f"TBK-SL-{next(_codigos)}")
    r = client.post(f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={"email_cliente": email}, headers=caja_h)
    assert r.status_code == 200, r.text
    return v


def integ(client, admin_h, v):
    return client.get(f"/api/v1/admin/ventas/{v['id_venta']}", headers=admin_h).json()["integraciones"]["softland"]


def ejemplo(**cambios):
    """Cuerpo válido según el contrato (montos cuadrados; el ejemplo del contrato es solo de formato)."""
    p = {
        "folio": 60005,
        "fecha": softland.hoy().isoformat(),
        "cod_bodega": "EVE",
        "cod_aux": "AUXTIENDA",
        "cod_vendedor": "VEV",
        "oc_numero": "3031",
        "email_cliente": "noreply@devir.cl",
        "neto_afecto": 14286,
        "iva": 2714,
        "total": 17000,
        "sub_total": 14286,
        "productos": [
            {"cod_prod": "JCCPOKCOPRGAEXDCYBOX", "cantidad": 3, "precio_unitario": 4761.9048, "descripcion": "POK A"}
        ],
    }
    p.update(cambios)
    return p


# --- Cuerpo enviado --------------------------------------------------------------------


def test_cuerpo_exacto_del_contrato(client, caja_h, admin_h, srv):
    v = boleta(client, caja_h)
    path, body, autorizacion = srv.de(SL)[0]
    assert autorizacion == f"Bearer {TOKEN}"
    assert list(body) == list(softland.CAMPOS)  # exactamente estos campos, sin "usuario"
    assert "usuario" not in body
    assert body["fecha"] == v["fecha_hora"][:10] and len(body["fecha"]) == 10  # AAAA-MM-DD
    assert body["oc_numero"] == str(v["id_venta"]) and isinstance(body["oc_numero"], str)
    assert body["email_cliente"] == EMAIL
    assert (body["cod_bodega"], body["cod_aux"], body["cod_vendedor"]) == ("EVE", "AUXTIENDA", "VEV")
    assert body["neto_afecto"] + body["iva"] == body["total"] == 43970 and body["sub_total"] == body["neto_afecto"]
    for ln in body["productos"]:
        assert list(ln) == list(softland.CAMPOS_PRODUCTO)
    # precio unitario neto (no con IVA), hasta 4 decimales, y las líneas suman el neto
    dados = body["productos"][1]
    assert dados["cod_prod"] == "JM-5002" and dados["cantidad"] == 2 and dados["precio_unitario"] < 6990
    assert round(sum(ln["cantidad"] * ln["precio_unitario"] for ln in body["productos"])) == body["neto_afecto"]
    softland.validar(body)


def test_content_type_json_y_ruta_de_la_base_configurada(client, caja_h, srv, monkeypatch):
    vistos = []

    def capturar(request):
        vistos.append((str(request.url), request.headers.get("content-type")))
        return srv(request)

    monkeypatch.setattr(documentos, "cliente_http", lambda: httpx.Client(transport=httpx.MockTransport(capturar)))
    boleta(client, caja_h)
    assert (f"http://127.0.0.1:8010{SL}", "application/json") in vistos


def test_bodega_vendedor_y_auxiliar_salen_de_la_configuracion(client, caja_h, admin_h, srv, monkeypatch):
    monkeypatch.setattr(settings, "erp_cod_bodega", "TDA")
    monkeypatch.setattr(settings, "erp_cod_vendedor", "V01")
    v = boleta(client, caja_h)
    assert srv.de(SL)[0][1]["cod_bodega"] == "TDA" and srv.de(SL)[0][1]["cod_vendedor"] == "V01"
    # la sucursal puede definir su propia bodega (valida largo y espacios del contrato)
    url = f"/api/v1/admin/sucursales/{v['id_sucursal']}"
    assert client.patch(url, json={"erp_cod_bodega": "BODEGA LARGA"}, headers=admin_h).status_code == 422
    assert client.patch(url, json={"erp_cod_vendedor": "VEND1"}, headers=admin_h).status_code == 422
    assert client.patch(url, json={"erp_cod_bodega": "EVE2"}, headers=admin_h).status_code == 200
    boleta(client, caja_h)
    assert srv.de(SL)[1][1]["cod_bodega"] == "EVE2"


def test_sin_email_usa_el_correo_por_defecto(client, caja_h, srv, monkeypatch):
    monkeypatch.setattr(settings, "dte_correo_receptor_defecto", "noreply@devir.cl")
    boleta(client, caja_h, email=None)
    assert srv.de(SL)[0][1]["email_cliente"] == "noreply@devir.cl"


# --- Respuestas del servicio -------------------------------------------------------------


def test_201_guarda_nro_int(client, caja_h, admin_h, srv):
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "ok" and s["nro_int"] == 5001 and s["base"] == "prueba" and not s["simulado"]


def test_409_queda_para_revisar_y_no_se_reintenta(client, caja_h, admin_h, srv):
    srv.folios_softland[61949] = 4999  # el folio ya existe en Softland
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "revisar" and s["codigo_error"] == "BOLETA_FOLIO_EXISTE" and s["nro_int"] is None
    assert "ya existía" in s["ultimo_error"]
    assert client.post("/api/v1/admin/integraciones/procesar", headers=admin_h).json()["envios_erp_procesados"] == 0
    r = client.post(f"/api/v1/admin/ventas/{v['id_venta']}/integraciones/reintentar?paso=softland", headers=admin_h)
    assert r.status_code == 409
    client.post(f"/api/v1/admin/ventas/{v['id_venta']}/integraciones/reintentar", headers=admin_h)  # flujo completo
    assert len(srv.de(SL)) == 1  # nunca se volvió a enviar


def test_503_ocupado_se_reintenta_con_el_mismo_cuerpo(client, caja_h, admin_h, srv):
    srv.fallar_softland = 1
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "error" and s["codigo_error"] == "SOFTLAND_OCUPADO" and s["reintentable"]
    assert client.post("/api/v1/admin/integraciones/procesar", headers=admin_h).json()["envios_erp_procesados"] == 1
    assert integ(client, admin_h, v)["estado"] == "ok"
    a, b = srv.de(SL)
    assert a[1] == b[1]


def test_timeout_reintentable_y_si_ya_quedo_responde_409(client, caja_h, admin_h, srv, monkeypatch):
    """Si el registro alcanzó a quedar pero la respuesta se perdió, el reintento responde 409 y no duplica."""

    def lento(request):
        r = srv(request)  # el servicio registra...
        if request.url.path == SL:
            raise httpx.ReadTimeout("sin respuesta")  # ...pero la respuesta no llega
        return r

    monkeypatch.setattr(documentos, "cliente_http", lambda: httpx.Client(transport=httpx.MockTransport(lento)))
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "error" and s["codigo_error"] == "SIN_RESPUESTA" and s["reintentable"]
    monkeypatch.setattr(documentos, "cliente_http", lambda: httpx.Client(transport=httpx.MockTransport(srv)))
    client.post("/api/v1/admin/integraciones/procesar", headers=admin_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "revisar" and len(srv.folios_softland) == 1


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "AUTH_INVALID"),
        (401, "CLIENT_REVOKED"),
        (403, "BASE_NO_PERMITIDA"),
        (403, "BODEGA_NO_PERMITIDA"),
        (422, "VALIDATION_ERROR"),
        (422, "BOLETA_DESCUADRADA"),
        (422, "REFERENCIA_NO_EXISTE"),
        (413, "BODY_DEMASIADO_GRANDE"),
    ],
)
def test_errores_que_no_se_reintentan_solos(client, caja_h, admin_h, srv, status, code):
    srv.respuestas_softland = [(status, code)]
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "error" and s["codigo_error"] == code and s["reintentable"] is False
    assert f"HTTP {status} {code}" in s["ultimo_error"]
    assert client.post("/api/v1/admin/integraciones/procesar", headers=admin_h).json()["envios_erp_procesados"] == 0
    # corregido el problema, el administrador puede reintentar a mano
    r = client.post(f"/api/v1/admin/ventas/{v['id_venta']}/integraciones/reintentar?paso=softland", headers=admin_h)
    assert r.json()["integraciones"]["softland"]["estado"] == "ok" and len(srv.de(SL)) == 2


@pytest.mark.parametrize("code", ["SOFTLAND_OCUPADO", "SOFTLAND_NO_DISPONIBLE", "ESCRITURA_DESHABILITADA"])
def test_errores_503_reintentables(client, caja_h, admin_h, srv, code):
    srv.respuestas_softland = [(503, code)]
    v = boleta(client, caja_h)
    assert integ(client, admin_h, v)["reintentable"] is True
    client.post("/api/v1/admin/integraciones/procesar", headers=admin_h)
    assert integ(client, admin_h, v)["estado"] == "ok"


def test_201_con_datos_inesperados_queda_para_revisar(client, caja_h, admin_h, srv, monkeypatch):
    def raro(request):
        r = srv(request)
        if request.url.path == SL:
            return httpx.Response(201, json={"data": {"base": "devir", "tipo": "B", "folio": 1, "nro_int": 9}})
        return r

    monkeypatch.setattr(documentos, "cliente_http", lambda: httpx.Client(transport=httpx.MockTransport(raro)))
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["estado"] == "revisar" and s["codigo_error"] == "RESPUESTA_INESPERADA"


# --- Configuración y privacidad ----------------------------------------------------------


@pytest.mark.parametrize("token", ["", "token-de-lectura"])
def test_sin_token_de_escritura_no_se_llama_al_servicio(client, caja_h, admin_h, srv, monkeypatch, token):
    monkeypatch.setattr(settings, "softland_token", token)
    v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert s["codigo_error"] == "CONFIG_TOKEN" and s["reintentable"] is False and srv.de(SL) == []


def test_base_devir_usa_su_propia_ruta(monkeypatch):
    monkeypatch.setattr(settings, "softland_base", "devir")
    assert softland.ruta_boletas() == "/api/v1/write/devir/boletas-simples"


def test_token_y_email_no_quedan_en_logs(client, caja_h, admin_h, srv, monkeypatch, caplog):
    srv.respuestas_softland = [(422, "VALIDATION_ERROR")]
    # el servicio podría repetir datos del cuerpo en su mensaje
    monkeypatch.setattr(
        "tests.test_integraciones._error",
        lambda st, code, message="": httpx.Response(
            st, json={"error": {"code": code, "message": f"{EMAIL} {TOKEN} inválido"}, "metadata": {}}
        ),
    )
    with caplog.at_level(logging.DEBUG):
        v = boleta(client, caja_h)
    s = integ(client, admin_h, v)
    assert EMAIL not in caplog.text and TOKEN not in caplog.text
    assert EMAIL not in s["ultimo_error"] and TOKEN not in s["ultimo_error"]


def test_semaforo_usa_health(client, monkeypatch):
    def health(url, timeout=3.0):
        assert url == "http://127.0.0.1:8010/api/v1/write/health"
        return httpx.Response(
            200,
            json={
                "data": {"status": "ok", "service": "api-bridges-write"},
                "metadata": {
                    "request_id": "x",
                    "app_env": "production",
                    "prueba_enabled": True,
                    "devir_writable": False,
                },
            },
        )

    monkeypatch.setattr(settings, "softland_write_url", "http://127.0.0.1:8010")
    monkeypatch.setattr(red, "tcp_ok", lambda url, timeout=3.0: (True, 1))
    monkeypatch.setattr(softland.httpx, "get", health)
    r = client.get("/api/v1/estado/conexiones", params={"forzar": True}).json()
    assert r["softland"]["estado"] == "ok"
    monkeypatch.setattr(settings, "softland_base", "devir")
    r = client.get("/api/v1/estado/conexiones", params={"forzar": True}).json()
    assert r["softland"]["estado"] == "sin_conexion" and "devir" in r["softland"]["detalle"]


# --- Validación local (mismas reglas que el servicio) ------------------------------------


def test_ejemplo_valido():
    softland.validar(ejemplo())


@pytest.mark.parametrize(
    "cambios,texto",
    [
        ({"usuario": "pos_user"}, "campos no permitidos: usuario"),
        ({"oc_numero": 3031}, "oc_numero: debe ser texto"),
        ({"fecha": "2026-28-03"}, "fecha"),
        ({"fecha": "28-12-2026"}, "fecha: debe ser AAAA-MM-DD"),
        ({"folio": True}, "folio"),
        ({"folio": 0}, "folio"),
        ({"total": 17001}, "neto_afecto + iva"),
        ({"sub_total": 14285}, "sub_total"),
        ({"iva": 2716, "total": 17002}, "IVA"),
        ({"cod_bodega": "EVE "}, "cod_bodega: tiene espacios al inicio o al final"),
        ({"cod_vendedor": "VEND1"}, "cod_vendedor: tiene 5 caracteres (máximo 4)"),
        ({"oc_numero": "x" * 27}, "oc_numero: tiene 27 caracteres"),
        ({"email_cliente": "a@b"}, "email_cliente"),
        ({"email_cliente": "a@@b.cl"}, "email_cliente"),
        ({"neto_afecto": 14286.0}, "neto_afecto"),
    ],
)
def test_validacion_local_rechaza(cambios, texto):
    with pytest.raises(softland.ErrorSoftland) as e:
        softland.validar(ejemplo(**cambios))
    assert e.value.codigo == "VALIDACION_LOCAL" and not e.value.reintentable and texto in str(e.value)


def test_fecha_futura_o_de_mas_de_60_dias():
    hoy = softland.hoy()
    softland.validar(ejemplo(fecha=(hoy - timedelta(days=60)).isoformat()))
    for f in (hoy + timedelta(days=1), hoy - timedelta(days=61)):
        with pytest.raises(softland.ErrorSoftland, match="fecha"):
            softland.validar(ejemplo(fecha=f.isoformat()))


def test_lineas_productos():
    ln = {"cod_prod": "JM-1", "cantidad": 1, "precio_unitario": 357.15, "descripcion": "Producto"}
    with pytest.raises(softland.ErrorSoftland, match="41 líneas"):
        softland.validar(
            ejemplo(productos=[dict(ln) for _ in range(41)], neto_afecto=14643, sub_total=14643, iva=2782, total=17425)
        )
    for malo, texto in (
        ({"cod_prod": "X" * 21}, "cod_prod: tiene 21"),
        ({"descripcion": " POK"}, "descripcion: tiene espacios"),
        ({"descripcion": "POK\tA"}, "caracteres de control"),
        ({"precio_unitario": 4761.90476}, "4 decimales"),
        ({"cantidad": 0}, "cantidad"),
        ({"usuario": "x"}, "campos no válidos"),
    ):
        p = ejemplo()
        p["productos"][0].update(malo)
        with pytest.raises(softland.ErrorSoftland, match=texto):
            softland.validar(p)


def test_cuadratura_usa_la_suma_de_lineas_redondeadas():
    """10 líneas de $0,4: sin redondear suman $4, pero redondeadas suman $0, a 1 peso del neto ($1).

    API-Bridges-Write compara solo la suma de las líneas redondeadas, así que esta boleta se acepta.
    """
    ln = {"cod_prod": "JM-1", "cantidad": 1, "precio_unitario": 0.4, "descripcion": "Producto"}
    softland.validar(ejemplo(productos=[dict(ln) for _ in range(10)], neto_afecto=1, sub_total=1, iva=0, total=1))
    # con neto $2, las líneas redondeadas ($0) quedan a 2 pesos: se rechaza
    with pytest.raises(softland.ErrorSoftland, match="líneas redondeadas"):
        softland.validar(ejemplo(productos=[dict(ln) for _ in range(10)], neto_afecto=2, sub_total=2, iva=0, total=2))


def test_lineas_que_no_suman_el_neto():
    p = ejemplo()
    p["productos"][0]["precio_unitario"] = 1680.6723  # el ejemplo del contrato: 3 x 1.680,67 no da 14.286
    with pytest.raises(softland.ErrorSoftland, match="suma de las líneas"):
        softland.validar(p)


def test_venta_de_mas_de_40_lineas_no_se_envia(client, caja_h, admin_h, srv, monkeypatch):
    real = documentos.payload_softland

    def con_41(db, venta, doc):
        p = real(db, venta, doc)
        p["productos"] = p["productos"] * 41
        return p

    monkeypatch.setattr(documentos, "payload_softland", con_41)
    v = boleta(client, caja_h, items=(("P02", 1),))
    s = integ(client, admin_h, v)
    assert s["codigo_error"] == "VALIDACION_LOCAL" and "registrar a mano" in s["ultimo_error"] and srv.de(SL) == []
