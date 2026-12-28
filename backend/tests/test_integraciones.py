"""Blueline y Softland con un servidor HTTP simulado (misma forma que las respuestas reales)."""

import json

import httpx
import pytest

from app.config import settings
from app.integraciones import montos
from app.integraciones.blueline import decodificar_ted
from app.services import documentos
from tests.conftest import add, nueva_venta, pagar_tarjeta, venta_pagada

TED_ESCAPADO = '&amp;lt;TED version=\\"1.0\\"&amp;gt;&amp;lt;DD&amp;gt;&amp;lt;F&amp;gt;61948&amp;lt;/F&amp;gt;&amp;lt;/DD&amp;gt;&amp;lt;/TED&amp;gt;'  # noqa: E501


SL = "/api/v1/write/prueba/boletas-simples"  # API-Bridges-Write, base PRUEBA
TOKEN = "abw_token-de-prueba"


def _error(status: int, code: str, message: str = "Error de prueba") -> httpx.Response:
    return httpx.Response(status, json={"error": {"code": code, "message": message}, "metadata": {"request_id": "r-e"}})


class Servidor:
    """Blueline y API-Bridges-Write simulados, con las respuestas del contrato."""

    def __init__(self):
        self.llamadas = []
        self.fallar_ted = 0
        self.sin_red = False
        self.fallar_softland = 0  # cantidad de 503 SOFTLAND_OCUPADO antes de registrar
        self.respuestas_softland = []  # (status, code) a devolver antes de registrar
        self.folios_softland = {}  # folio tipo B ya registrado -> nro_int
        self.nro_int = 5000
        self.folio = 61948

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.sin_red:
            raise httpx.ConnectError("sin red")
        cuerpo = json.loads(request.content or b"{}")
        self.llamadas.append((request.url.path, cuerpo, request.headers.get("authorization")))
        if request.url.path == "/folio":
            self.folio += 1
            return httpx.Response(
                200, json={"codigo": 1, "folio": self.folio, "glosa": "Folios obtenidos correctamente"}
            )
        if request.url.path == "/ted":
            if self.fallar_ted:
                self.fallar_ted -= 1
                return httpx.Response(200, json={"codigo": 0, "glosa": "Error de prueba"})
            f = cuerpo["Encabezado"]["IdDoc"]["Folio"]
            return httpx.Response(
                200,
                json={
                    "URLPDF": f"https://pdf.test/{f}.pdf",
                    "XMLDTE": TED_ESCAPADO.replace('\\"', '"'),
                    "codigo": 1,
                    "folio": int(f),
                    "glosa": "Procesamiento OK",
                },
            )
        if request.url.path == SL:
            if request.headers.get("authorization") != f"Bearer {TOKEN}":
                return _error(401, "AUTH_INVALID")
            if self.respuestas_softland:
                return _error(*self.respuestas_softland.pop(0))
            if self.fallar_softland:
                self.fallar_softland -= 1
                return _error(503, "SOFTLAND_OCUPADO", "No alcanzó a escribir")
            folio = cuerpo["folio"]
            if folio in self.folios_softland:
                return _error(409, "BOLETA_FOLIO_EXISTE", "El folio tipo B ya existe")
            self.nro_int += 1
            self.folios_softland[folio] = self.nro_int
            return httpx.Response(
                201,
                json={
                    "data": {"base": "prueba", "tipo": "B", "folio": folio, "nro_int": self.nro_int},
                    "metadata": {"request_id": "r-1"},
                },
            )
        return httpx.Response(404)

    def de(self, ruta):
        ruta = SL if ruta == "/softland" else ruta
        return [c for c in self.llamadas if c[0] == ruta]


@pytest.fixture
def srv(monkeypatch):
    s = Servidor()
    monkeypatch.setattr(settings, "blueline_url_folio", "http://blueline.test/folio")
    monkeypatch.setattr(settings, "blueline_url_ted", "http://blueline.test/ted")
    monkeypatch.setattr(settings, "softland_write_url", "http://127.0.0.1:8010")
    monkeypatch.setattr(settings, "softland_base", "prueba")
    monkeypatch.setattr(settings, "softland_token", TOKEN)
    monkeypatch.setattr(settings, "dte_rut_emisor", "11111111-1")
    monkeypatch.setattr(documentos, "cliente_http", lambda: httpx.Client(transport=httpx.MockTransport(s)))
    return s


def test_montos_casos_reales():
    assert montos.neto_iva(19000) == (15966, 3034)
    assert montos.neto_iva(33000) == (27731, 5269)
    netos = montos.netos_por_linea([3 * 12990, 6990], montos.neto_iva(3 * 12990 + 6990)[0])
    assert sum(netos) == montos.neto_iva(3 * 12990 + 6990)[0]
    assert montos.precio_unitario_neto(32747, 3) == "10915.6667"


def test_decodifica_ted_doble_escapado():
    assert (
        decodificar_ted("&amp;lt;TED&amp;gt;&amp;lt;F&amp;gt;1&amp;lt;/F&amp;gt;&amp;lt;/TED&amp;gt;")
        == "<TED><F>1</F></TED>"
    )


def test_boleta_y_softland_flujo_completo(client, caja_h, admin_h, srv):
    v = venta_pagada(client, caja_h, (("P02", 1), ("P14", 2)))  # 29.990 + 13.980 = 43.970
    d = client.post(
        f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={"email_cliente": "c@example.com"}, headers=caja_h
    ).json()
    assert d["estado"] == "emitido" and not d["simulado"] and d["folio"] == 61949
    assert d["url_pdf"] == "https://pdf.test/61949.pdf" and d["ted"].startswith("<TED")
    # Cuerpo enviado a Blueline
    folio_body = srv.de("/folio")[0][1]
    assert folio_body == {"RUTEmisor": "11111111-1", "tipoDTE": 39}
    ted = srv.de("/ted")[0][1]
    tot = ted["Encabezado"]["Totales"]
    assert tot == {"MntNeto": "36950", "MntExe": "0", "IVA": "7020", "MntTotal": "43970"}
    assert sum(int(x["MontoItem"]) for x in ted["Detalle"]) == 36950
    assert ted["Detalle"][1]["VlrCodigo"] == "JM-5002" and ted["Detalle"][1]["QtyItem"] == "2"
    assert ted["Encabezado"]["Receptor"]["CorreoRecep"] == "c@example.com"
    assert ted["Encabezado"]["IdDoc"]["FchEmis"] == v["fecha_hora"][:10]
    # Softland (API-Bridges-Write): mismos datos, Bearer token, bodega de la sucursal
    path, body, autorizacion = srv.de("/softland")[0]
    assert autorizacion == f"Bearer {TOKEN}"
    assert body["folio"] == 61949 and body["total"] == 43970 and body["neto_afecto"] == 36950 and body["iva"] == 7020
    assert body["cod_bodega"] == "EVE" and body["fecha"] == v["fecha_hora"][:10]
    assert [p["cod_prod"] for p in body["productos"]] == ["JM-1002", "JM-5002"]
    assert client.get("/api/v1/admin/integraciones/pendientes", headers=admin_h).json() == {
        "boletas": [],
        "erp": [],
        "email": [],
    }


def test_si_falla_el_ted_se_reintenta_con_el_mismo_folio(client, caja_h, admin_h, srv):
    srv.fallar_ted = 1
    v = venta_pagada(client, caja_h)
    d = client.post(f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={}, headers=caja_h).json()
    assert d["estado"] == "folio_asignado" and d["folio"] == 61949 and "Error de prueba" in d["ultimo_error"]
    pend = client.get("/api/v1/admin/integraciones/pendientes", headers=admin_h).json()
    assert pend["boletas"][0]["folio"] == 61949
    r = client.post(f"/api/v1/admin/ventas/{v['id_venta']}/integraciones/reintentar", headers=admin_h).json()
    assert r["documento"]["estado"] == "emitido" and r["documento"]["folio"] == 61949
    assert len(srv.de("/folio")) == 1 and len(srv.de("/ted")) == 2  # no se consumió otro folio
    assert r["integraciones"]["softland"]["estado"] == "ok"


def test_sin_internet_queda_en_cola_y_se_procesa_despues(client, caja_h, admin_h, srv):
    srv.sin_red = True
    v = venta_pagada(client, caja_h)
    d = client.post(f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={}, headers=caja_h).json()
    assert d["estado"] == "error" and d["folio"] is None and "Sin conexión" in d["ultimo_error"]
    # La venta ya está pagada y el cajero puede seguir vendiendo
    v2 = nueva_venta(client, caja_h)
    assert add(client, caja_h, v2, id_producto="P02").status_code == 200
    srv.sin_red = False
    r = client.post("/api/v1/admin/integraciones/procesar", headers=admin_h).json()
    assert r["boletas_procesadas"] == 1
    venta = client.get(f"/api/v1/admin/ventas/{v['id_venta']}", headers=admin_h).json()
    assert venta["documento"]["estado"] == "emitido"


def test_boleta_no_se_emite_dos_veces(client, caja_h, srv):
    v = venta_pagada(client, caja_h)
    url = f"/api/v1/caja/ventas/{v['id_venta']}/boleta"
    a = client.post(url, json={}, headers=caja_h).json()
    b = client.post(url, json={}, headers=caja_h).json()
    assert a["folio"] == b["folio"] and len(srv.de("/folio")) == 1 and len(srv.de("/ted")) == 1


def test_estado_conexiones(client, monkeypatch):
    from app.integraciones import red

    monkeypatch.setattr(red, "tcp_ok", lambda url, timeout=3.0: (url == settings.internet_host, 5))
    monkeypatch.setattr(settings, "blueline_url_ted", "http://blueline.test:8080/ted")
    r = client.get("/api/v1/estado/conexiones", params={"forzar": True}).json()
    assert r["internet"]["estado"] == "ok" and r["blueline"]["estado"] == "sin_conexion"
    assert r["softland"]["estado"] == "simulado" and r["transbank"]["estado"] == "externo"


def test_pago_con_codigo_no_llama_a_integraciones(client, caja_h, srv):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    pagar_tarjeta(client, caja_h, v, "Z-1")
    assert srv.llamadas == []  # la boleta se genera solo al presionar "Generar boleta"
