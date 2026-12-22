from datetime import datetime
from zoneinfo import ZoneInfo

from tests.conftest import PIN_AUT, add, login_caja, nueva_venta, pagar_tarjeta, venta_pagada


def stock(client, h, pid):
    return next(p for p in client.get("/api/v1/caja/catalogo", headers=h).json() if p["id_producto"] == pid)["stock"]


# --- Inicio de caja ----------------------------------------------------------------


def test_inicio_de_caja_monto_opcional_y_retomar(client):
    h = login_caja(client)
    t = client.post("/api/v1/caja/turno", json={}, headers=h).json()
    assert t["monto_inicial"] is None and t["efectivo_esperado"] is None
    # Volver a iniciar retoma el mismo turno y permite declarar el monto
    t2 = client.post("/api/v1/caja/turno", json={"monto_inicial": 20000}, headers=h).json()
    assert t2["id_turno"] == t["id_turno"] and t2["monto_inicial"] == 20000


def test_no_vende_sin_iniciar_caja(client):
    h = login_caja(client)
    assert client.post("/api/v1/caja/ventas", headers=h).status_code == 409


def test_sesion(client, caja_h):
    s = client.get("/api/v1/caja/sesion", headers=caja_h).json()
    assert s["sucursal"]["nombre"] == "Tienda Demo" and s["turno"]["estado"] == "abierto"
    assert s["turno"]["apertura"][-6:] in ("-03:00", "-04:00")


# --- Catálogo de la sucursal (surtido) -------------------------------------------------


def test_catalogo_muestra_precio_vigente(client, caja_h):
    cat = {p["id_producto"]: p for p in client.get("/api/v1/caja/catalogo", headers=caja_h).json()}
    assert (
        cat["P01"]["precio_normal"] == 34990 and cat["P01"]["precio_evento"] == 29990 and cat["P01"]["precio"] == 29990
    )
    assert cat["P02"]["precio"] == 29990 and cat["P02"]["precio_evento"] is None
    assert cat["P09"]["disponibilidad"] == "agotado"


# --- Armado de la venta ---------------------------------------------------------------------


def test_agregar_por_codigo_de_barras_usa_precio_evento(client, caja_h):
    v = nueva_venta(client, caja_h)
    r = add(client, caja_h, v, codigo="7800000000001").json()
    d = r["detalles"][0]
    assert d["id_producto"] == "P01" and d["precio_lista"] == 29990 and r["total"] == 29990


def test_agregar_por_sku_y_suma(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, codigo="JM-5002")
    r = add(client, caja_h, v, codigo="jm-5002", cantidad=2).json()
    assert r["detalles"][0]["cantidad"] == 3 and r["total"] == 3 * 6990


def test_sin_stock_bloquea_si_la_sucursal_no_lo_permite(client, caja_h):
    v = nueva_venta(client, caja_h)
    r = add(client, caja_h, v, id_producto="P09")
    assert r.status_code == 409 and "sin stock" in r.json()["detail"]
    r = add(client, caja_h, v, id_producto="P04", cantidad=4)
    assert r.status_code == 409 and "solo quedan 3" in r.json()["detail"]


def test_fijar_cantidad_y_quitar(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    add(client, caja_h, v, id_producto="P13")
    url = f"/api/v1/caja/ventas/{v['id_venta']}/items"
    assert client.put(f"{url}/P02", json={"cantidad": 3}, headers=caja_h).json()["total"] == 3 * 29990 + 3990
    assert client.delete(f"{url}/P02", headers=caja_h).json()["total"] == 3990


# --- Cambio de precio con autorización -------------------------------------------------------


def _precio(client, h, v, pid, precio, **extra):
    return client.put(
        f"/api/v1/caja/ventas/{v['id_venta']}/items/{pid}/precio", json={"precio_unitario": precio, **extra}, headers=h
    )


def test_descuento_requiere_autorizacion_admin(client, caja_h, admin_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02", cantidad=5)  # 29.990 c/u
    r = _precio(client, caja_h, v, "P02", 28990)
    assert r.status_code == 409 and "autorización" in r.json()["detail"]
    r = _precio(client, caja_h, v, "P02", 28990, autorizacion={"username": "admin", "pin": "9999"})
    assert r.status_code == 403
    r = _precio(
        client, caja_h, v, "P02", 28990, motivo="Cliente frecuente", autorizacion={"username": "admin", "pin": PIN_AUT}
    )
    body = r.json()
    assert r.status_code == 200 and body["total"] == 5 * 28990 and body["descuento"] == 5 * 1000
    assert body["detalles"][0]["autorizado"] and body["detalles"][0]["descuento_unitario"] == 1000


def test_no_se_puede_subir_el_precio(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    assert _precio(client, caja_h, v, "P02", 30000).status_code == 422


def test_volver_al_precio_vigente_no_requiere_autorizacion(client, caja_h, admin_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    _precio(client, caja_h, v, "P02", 20000, autorizacion={"username": "admin", "pin": PIN_AUT})
    r = _precio(client, caja_h, v, "P02", 29990)
    assert r.status_code == 200 and r.json()["descuento"] == 0


def test_pin_autorizacion_vencido(client, caja_h, admin_h, db_session):
    from datetime import timedelta, timezone

    from app.models import Usuario

    with db_session() as s:
        a = s.query(Usuario).filter_by(username="admin").one()
        a.pin_autorizacion_vence = datetime.now(timezone.utc) - timedelta(minutes=1)
        s.commit()
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    r = _precio(client, caja_h, v, "P02", 1000, autorizacion={"username": "admin", "pin": PIN_AUT})
    assert r.status_code == 403 and "venció" in r.json()["detail"]


def test_autorizacion_rechazada_no_invalida_la_sesion_del_cajero(client, caja_h, admin_h):
    """Un PIN de administrador incorrecto rechaza el descuento (403), pero el cajero sigue con su sesión.

    Con 401 el frontend interpretaba "sesión expirada" y cerraba la sesión del cajero.
    """
    from app.services import auth

    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    for _ in range(auth.MAX_INTENTOS + 1):  # incluye el bloqueo por demasiados intentos
        r = _precio(client, caja_h, v, "P02", 20000, autorizacion={"username": "admin", "pin": "123456"})
        assert r.status_code == 403, r.json()
    assert "intentos" in r.json()["detail"]
    assert client.get("/api/v1/caja/sesion", headers=caja_h).status_code == 200


# --- Pago ------------------------------------------------------------------------------------


def test_pago_tarjeta_con_codigo_transbank(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02", cantidad=2)
    r = pagar_tarjeta(client, caja_h, v, "TBK-123456", tipo_tarjeta="credito", cuotas=3).json()
    assert r["estado"] == "pagada" and r["pago"]["codigo_transaccion"] == "TBK-123456" and r["pago"]["cuotas"] == 3
    assert r["documento"]["estado"] == "no_solicitado"
    assert stock(client, caja_h, "P02") == 18


def test_tarjeta_sin_codigo_y_codigo_repetido(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    r = client.post(f"/api/v1/caja/ventas/{v['id_venta']}/pagar", json={"medio": "tarjeta"}, headers=caja_h)
    assert r.status_code == 422
    venta_pagada(client, caja_h, codigo="TBK-9")
    v2 = nueva_venta(client, caja_h)
    add(client, caja_h, v2, id_producto="P02")
    r = pagar_tarjeta(client, caja_h, v2, "TBK-9")
    assert r.status_code == 409 and "ya fue registrado" in r.json()["detail"]


def test_pago_efectivo_con_vuelto(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P14")  # 6.990
    url = f"/api/v1/caja/ventas/{v['id_venta']}/pagar"
    assert client.post(url, json={"medio": "efectivo", "monto_recibido": 5000}, headers=caja_h).status_code == 422
    r = client.post(url, json={"medio": "efectivo", "monto_recibido": 10000}, headers=caja_h).json()
    assert r["pago"]["vuelto"] == 3010 and r["estado"] == "pagada"


def test_idempotencia(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    a = pagar_tarjeta(client, caja_h, v, "TBK-1", clave_idempotencia="k1")
    b = pagar_tarjeta(client, caja_h, v, "TBK-1", clave_idempotencia="k1")
    assert a.status_code == b.status_code == 200 and stock(client, caja_h, "P02") == 19


def test_dos_cajas_ultima_unidad(client, caja_h):
    h2 = login_caja(client, "cajero2", "5678", "Caja 2")
    client.post("/api/v1/caja/turno", json={}, headers=h2)
    v1, v2 = nueva_venta(client, caja_h), nueva_venta(client, h2)
    add(client, caja_h, v1, id_producto="P04", cantidad=2)
    add(client, h2, v2, id_producto="P04", cantidad=2)
    assert pagar_tarjeta(client, caja_h, v1, "TBK-A1").status_code == 200
    r = pagar_tarjeta(client, h2, v2, "TBK-A2")
    assert r.status_code == 409 and "Stock insuficiente" in r.json()["detail"]


def test_cancelar(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    assert client.post(f"/api/v1/caja/ventas/{v['id_venta']}/cancelar", headers=caja_h).json()["estado"] == "cancelada"
    assert stock(client, caja_h, "P02") == 20


# --- Boleta (modo simulado) y cierre ----------------------------------------------------------------


def test_generar_boleta_simulada_y_envio_erp(client, caja_h, admin_h):
    v = venta_pagada(client, caja_h, (("P02", 1),))
    r = client.post(
        f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={"email_cliente": "cliente@example.com"}, headers=caja_h
    )
    d = r.json()
    assert r.status_code == 200 and d["estado"] == "emitido" and d["simulado"] and d["folio"]
    assert d["neto"] == 25202 and d["iva"] == 4788  # 29.990 / 1,19
    venta = client.get(f"/api/v1/admin/ventas/{v['id_venta']}", headers=admin_h).json()
    assert venta["email_cliente"] == "cliente@example.com"
    assert client.get("/api/v1/admin/integraciones/pendientes", headers=admin_h).json() == {
        "boletas": [],
        "erp": [],
        "email": [],
    }


def test_no_boleta_sin_pagar(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02")
    assert client.post(f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={}, headers=caja_h).status_code == 409


def test_cierre_con_cuadratura_opcional(client, caja_h):
    client.post("/api/v1/caja/turno", json={"monto_inicial": 20000}, headers=caja_h)
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P14")
    client.post(f"/api/v1/caja/ventas/{v['id_venta']}/pagar", json={"medio": "efectivo"}, headers=caja_h)
    venta_pagada(client, caja_h, (("P02", 1),), "T-X")
    t = client.post("/api/v1/caja/turno/cerrar", json={"monto_contado": 26000}, headers=caja_h).json()
    assert t["total_por_medio"] == {"efectivo": 6990, "tarjeta": 29990}
    assert t["efectivo_esperado"] == 26990 and t["diferencia"] == -990


def test_no_cierra_con_venta_en_curso(client, caja_h):
    nueva_venta(client, caja_h)
    assert client.post("/api/v1/caja/turno/cerrar", json={}, headers=caja_h).status_code == 409


def test_fechas_en_hora_de_chile(client, caja_h):
    v = venta_pagada(client, caja_h)
    esperado = datetime.now(ZoneInfo("America/Santiago")).isoformat()[-6:]
    assert v["fecha_hora"].endswith(esperado) and v["fecha_pago"].endswith(esperado)
