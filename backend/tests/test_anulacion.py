"""Anulación por el total: PIN de autorización, nota de crédito si hay boleta, stock devuelto o perdido."""

from tests.conftest import PIN_AUT, venta_pagada
from tests.test_admin import sid_demo, surtido
from tests.test_flujo_boleta import smtp  # noqa: F401
from tests.test_integraciones import Servidor, srv  # noqa: F401


def anular(client, h, id_venta, **datos):
    body = {"motivo": "Cliente desiste de la compra", "devolver_stock": True, "pin_autorizacion": PIN_AUT, **datos}
    return client.post(f"/api/v1/admin/ventas/{id_venta}/anular", json=body, headers=h)


def movimientos(client, h, sid, id_venta):
    ms = client.get(f"/api/v1/admin/sucursales/{sid}/stock/movimientos", headers=h).json()
    return [m for m in ms if m.get("id_venta") == id_venta]


def boleta(client, caja_h, v, email=None):
    client.post(
        f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={"email_cliente": email} if email else {}, headers=caja_h
    )


def test_sin_boleta_devuelve_stock_y_queda_en_historial(client, admin_h, caja_h):
    sid = sid_demo(client, admin_h)
    v = venta_pagada(client, caja_h, (("P02", 2),))
    assert surtido(client, admin_h, sid)["P02"]["stock"] == 18
    r = anular(client, admin_h, v["id_venta"], motivo="Error de digitación")
    assert r.status_code == 200, r.text
    a = r.json()["anulacion"]
    assert r.json()["estado"] == "anulada" and a["stock_devuelto"] is True and a["folio_nota_credito"] is None
    assert a["por"] == "Administrador Demo" and a["fecha"]
    assert surtido(client, admin_h, sid)["P02"]["stock"] == 20
    assert sorted((m["tipo"], m["cantidad"]) for m in movimientos(client, admin_h, sid, v["id_venta"])) == [
        ("anulacion_venta", 2),
        ("venta", -2),
    ]


def test_pin_obligatorio_y_validado(client, admin_h, caja_h):
    v = venta_pagada(client, caja_h)
    r = client.post(
        f"/api/v1/admin/ventas/{v['id_venta']}/anular",
        json={"motivo": "Cliente desiste", "devolver_stock": True},
        headers=admin_h,
    )
    assert r.status_code == 422
    r = anular(client, admin_h, v["id_venta"], pin_autorizacion="9999")
    assert r.status_code == 403 and "Autorización rechazada" in r.json()["detail"]
    assert client.get(f"/api/v1/admin/ventas/{v['id_venta']}", headers=admin_h).json()["estado"] == "pagada"


def test_con_boleta_exige_nota_de_credito_y_puede_no_devolver_stock(client, admin_h, caja_h):
    sid = sid_demo(client, admin_h)
    v = venta_pagada(client, caja_h, (("P02", 3),))
    boleta(client, caja_h, v)
    r = anular(client, admin_h, v["id_venta"])
    assert r.status_code == 409 and "nota de crédito" in r.json()["detail"]
    r = anular(client, admin_h, v["id_venta"], devolver_stock=False, folio_nota_credito=5501, motivo="Producto dañado")
    assert r.status_code == 200, r.text
    a = r.json()["anulacion"]
    assert a["folio_nota_credito"] == 5501 and a["folio_boleta"] and a["stock_devuelto"] is False
    assert surtido(client, admin_h, sid)["P02"]["stock"] == 17  # no vuelve al stock
    ms = sorted((m["tipo"], m["cantidad"], m["motivo"]) for m in movimientos(client, admin_h, sid, v["id_venta"]))
    assert ms == [("anulacion_venta", 3, None), ("decremento", -3, "perdida"), ("venta", -3, None)]
    [m] = [m for m in movimientos(client, admin_h, sid, v["id_venta"]) if m["tipo"] == "decremento"]
    assert "No devuelto al stock" in m["observacion"] and "NC N° 5501" in m["observacion"]
    assert m["documento_referencia"] == "NC 5501"
    # En el informe no cuenta como vendido: aparece como decremento
    p02 = next(
        p
        for p in client.get(f"/api/v1/admin/sucursales/{sid}/reporte", headers=admin_h).json()["productos"]
        if p["sku"] == "JM-1002"
    )
    assert p02["vendido"] == 0 and p02["decrementos"] == 3 and p02["stock_final"] == 17
    # La boleta queda registrada como emitida (la NC la deja sin efecto)
    assert r.json()["documento"]["estado"] == "emitido"


def test_nota_de_credito_no_se_repite_ni_aplica_sin_boleta(client, admin_h, caja_h):
    v1, v2, v3 = (venta_pagada(client, caja_h, codigo=f"TBK-10{i}") for i in range(3))
    boleta(client, caja_h, v1)
    boleta(client, caja_h, v2)
    assert anular(client, admin_h, v1["id_venta"], folio_nota_credito=700).status_code == 200
    r = anular(client, admin_h, v2["id_venta"], folio_nota_credito=700)
    assert r.status_code == 409 and "ya está registrada" in r.json()["detail"]
    r = anular(client, admin_h, v3["id_venta"], folio_nota_credito=701)
    assert r.status_code == 409 and "no corresponde" in r.json()["detail"]
    assert anular(client, admin_h, v1["id_venta"], folio_nota_credito=702).status_code == 409  # ya anulada


def test_envios_pendientes_se_cancelan_al_anular(client, admin_h, caja_h, srv, smtp):  # noqa: F811
    srv.fallar_softland = 5
    smtp.fallar = 5
    v = venta_pagada(client, caja_h)
    boleta(client, caja_h, v, "cliente@example.com")
    r = anular(client, admin_h, v["id_venta"], folio_nota_credito=880)
    assert r.status_code == 200 and r.json()["advertencias"] == []
    pend = client.get("/api/v1/admin/integraciones/pendientes", headers=admin_h).json()
    assert pend == {"boletas": [], "erp": [], "email": []}
    srv.fallar_softland = smtp.fallar = 0
    client.post("/api/v1/admin/integraciones/procesar", headers=admin_h)
    assert len(srv.de("/softland")) == 1 and smtp.enviados == []  # solo el intento fallido previo


def test_aviso_si_ya_estaba_en_softland(client, admin_h, caja_h, srv):  # noqa: F811
    v = venta_pagada(client, caja_h)
    boleta(client, caja_h, v)
    r = anular(client, admin_h, v["id_venta"], folio_nota_credito=990)
    assert any("Softland" in a for a in r.json()["advertencias"])


def test_folio_asignado_sin_emitir_queda_anulado_sin_reintentos(client, admin_h, caja_h, srv):  # noqa: F811
    srv.fallar_ted = 5
    v = venta_pagada(client, caja_h)
    boleta(client, caja_h, v)
    r = anular(client, admin_h, v["id_venta"])  # no hay boleta emitida: no se pide NC
    assert r.status_code == 200 and r.json()["documento"]["estado"] == "anulado"
    srv.fallar_ted = 0
    client.post("/api/v1/admin/integraciones/procesar", headers=admin_h)
    assert len(srv.de("/ted")) == 1
