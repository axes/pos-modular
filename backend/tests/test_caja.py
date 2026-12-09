from tests.conftest import login_caja


def nueva_venta(client, h):
    r = client.post("/api/v1/caja/ventas", headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def add(client, h, v, **body):
    return client.post(f"/api/v1/caja/ventas/{v['id_venta']}/items", json=body, headers=h)


def pagar(client, h, v, **body):
    return client.post(f"/api/v1/caja/ventas/{v['id_venta']}/pagar", json={"medio": "tarjeta", **body}, headers=h)


def stock_caja(client, h, pid):
    return next(p["stock"] for p in client.get("/api/v1/caja/catalogo", headers=h).json() if p["id_producto"] == pid)


# --- Sesión y turno --------------------------------------------------------------


def test_sesion_sin_turno(client):
    h = login_caja(client)
    s = client.get("/api/v1/caja/sesion", headers=h).json()
    assert s["usuario"]["username"] == "cajero1" and s["terminal"]["nombre"] == "Caja 1" and s["turno"] is None


def test_no_vende_sin_turno(client):
    h = login_caja(client)
    r = client.post("/api/v1/caja/ventas", headers=h)
    assert r.status_code == 409 and "turno" in r.json()["detail"]


def test_sesion_con_turno(client, caja_h):
    t = client.get("/api/v1/caja/sesion", headers=caja_h).json()["turno"]
    assert t["estado"] == "abierto" and t["monto_inicial"] == 20000
    assert t["apertura"][-6:] in ("-03:00", "-04:00")


def test_un_turno_por_terminal(client, caja_h):
    h2 = login_caja(client, "cajero2", "5678", "Caja 1")
    r = client.post("/api/v1/caja/turno", json={}, headers=h2)
    assert r.status_code == 409 and "Cajero Demo 1" in r.json()["detail"]


def test_un_turno_por_cajero(client, caja_h):
    h = login_caja(client, terminal="Caja 2")
    r = client.post("/api/v1/caja/turno", json={}, headers=h)
    assert r.status_code == 409 and "Caja 1" in r.json()["detail"]


def test_dos_cajas_en_paralelo(client, caja_h):
    h2 = login_caja(client, "cajero2", "5678", "Caja 2")
    assert client.post("/api/v1/caja/turno", json={}, headers=h2).status_code == 201
    v1, v2 = nueva_venta(client, caja_h), nueva_venta(client, h2)
    assert v1["terminal"] == "Caja 1" and v2["terminal"] == "Caja 2"
    # Un cajero no ve ventas de otro terminal.
    assert client.get(f"/api/v1/caja/ventas/{v2['id_venta']}", headers=caja_h).status_code == 404


# --- Catálogo con stock ----------------------------------------------------------------


def test_catalogo_de_la_sucursal_con_stock(client, caja_h):
    cat = {p["id_producto"]: p for p in client.get("/api/v1/caja/catalogo", headers=caja_h).json()}
    assert cat["P01"]["stock"] == 20 and cat["P09"]["disponibilidad"] == "agotado"
    vendibles = client.get("/api/v1/caja/catalogo", params={"solo_vendibles": True}, headers=caja_h).json()
    assert len(vendibles) == 15
    assert [p["sku"] for p in client.get("/api/v1/caja/catalogo", params={"q": "dados"}, headers=caja_h).json()] == [
        "JM-5002"
    ]


# --- Venta -------------------------------------------------------------------------


def test_total_calculado_en_servidor(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    r = add(client, caja_h, v, sku="jm-5002", cantidad=2).json()
    assert r["total"] == 34990 + 2 * 6990 and r["cantidad_items"] == 3 and r["numero"].startswith("V-")


def test_agregar_mismo_producto_suma(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P08")
    r = add(client, caja_h, v, id_producto="P08").json()
    assert len(r["detalles"]) == 1 and r["detalles"][0]["cantidad"] == 2


def test_no_agrega_agotado_ni_mas_que_el_stock(client, caja_h):
    v = nueva_venta(client, caja_h)
    r = add(client, caja_h, v, id_producto="P09")
    assert r.status_code == 409 and "agotado" in r.json()["detail"]
    r = add(client, caja_h, v, id_producto="P04", cantidad=4)  # stock 3
    assert r.status_code == 409 and "solo quedan 3" in r.json()["detail"]


def test_maximo_9_por_producto(client, caja_h):
    v = nueva_venta(client, caja_h)
    assert add(client, caja_h, v, id_producto="P01", cantidad=9).status_code == 200
    assert add(client, caja_h, v, id_producto="P01").status_code == 409
    assert add(client, caja_h, v, id_producto="P02", cantidad=10).status_code == 422


def test_fijar_cantidad_y_quitar(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    add(client, caja_h, v, id_producto="P13")
    url = f"/api/v1/caja/ventas/{v['id_venta']}/items"
    assert client.put(f"{url}/P01", json={"cantidad": 3}, headers=caja_h).json()["total"] == 3 * 34990 + 3990
    r = client.delete(f"{url}/P01", headers=caja_h).json()
    assert [d["id_producto"] for d in r["detalles"]] == ["P13"] and r["total"] == 3990
    assert client.put(f"{url}/P05", json={"cantidad": 1}, headers=caja_h).status_code == 404


def test_precio_se_congela_al_agregar(client, caja_h, db_session):
    from app.models import Producto

    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    with db_session() as s:
        s.get(Producto, "P01").precio = 99990
        s.commit()
    r = add(client, caja_h, v, id_producto="P01").json()
    assert r["detalles"][0]["precio_unitario"] == 34990 and r["total"] == 2 * 34990


def test_cancelar_venta(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    r = client.post(f"/api/v1/caja/ventas/{v['id_venta']}/cancelar", headers=caja_h)
    assert r.json()["estado"] == "cancelada"
    assert add(client, caja_h, v, id_producto="P02").status_code == 409
    assert stock_caja(client, caja_h, "P01") == 20  # cancelar no toca stock


# --- Pago simulado y stock ------------------------------------------------------------------


def test_pago_aprobado_descuenta_stock(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01", cantidad=2)
    assert stock_caja(client, caja_h, "P01") == 20  # el carrito no reserva
    r = pagar(client, caja_h, v).json()
    assert r["estado"] == "pagada" and r["medio_pago"] == "tarjeta"
    assert r["ultimo_pago"]["estado"] == "aprobado" and r["ultimo_pago"]["identificador_externo"].startswith("SIM-")
    assert stock_caja(client, caja_h, "P01") == 18
    assert add(client, caja_h, v, id_producto="P02").status_code == 409  # pagada no se edita


def test_pago_rechazado_no_descuenta_y_permite_reintentar(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    r = pagar(client, caja_h, v, resultado="rechazado").json()
    assert r["estado"] == "abierta" and r["ultimo_pago"]["estado"] == "rechazado"
    assert stock_caja(client, caja_h, "P01") == 20
    assert pagar(client, caja_h, v).json()["estado"] == "pagada"


def test_no_paga_venta_vacia(client, caja_h):
    v = nueva_venta(client, caja_h)
    assert pagar(client, caja_h, v).status_code == 409


def test_idempotencia_no_cobra_dos_veces(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    a = pagar(client, caja_h, v, clave_idempotencia="k-1")
    b = pagar(client, caja_h, v, clave_idempotencia="k-1")
    assert a.status_code == b.status_code == 200 and b.json()["estado"] == "pagada"
    assert stock_caja(client, caja_h, "P01") == 19


def test_stock_insuficiente_al_pagar_entre_dos_cajas(client, caja_h):
    """P04 tiene 3 unidades: dos cajas lo ponen en el carrito; solo la primera que paga lo obtiene."""
    h2 = login_caja(client, "cajero2", "5678", "Caja 2")
    client.post("/api/v1/caja/turno", json={}, headers=h2)
    v1, v2 = nueva_venta(client, caja_h), nueva_venta(client, h2)
    add(client, caja_h, v1, id_producto="P04", cantidad=2)
    add(client, h2, v2, id_producto="P04", cantidad=2)
    assert pagar(client, caja_h, v1).json()["estado"] == "pagada"
    r = pagar(client, h2, v2)
    assert r.status_code == 409 and "Stock insuficiente" in r.json()["detail"]
    assert client.get(f"/api/v1/caja/ventas/{v2['id_venta']}", headers=h2).json()["estado"] == "abierta"
    assert stock_caja(client, caja_h, "P04") == 1


def test_medio_de_pago_invalido(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    assert pagar(client, caja_h, v, medio="bitcoin").status_code == 422


# --- Cierre de turno --------------------------------------------------------------------


def test_cierre_con_cuadratura(client, caja_h):
    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P14")  # 6.990
    pagar(client, caja_h, v, medio="efectivo")
    v2 = nueva_venta(client, caja_h)
    add(client, caja_h, v2, id_producto="P01")
    pagar(client, caja_h, v2)  # tarjeta 34.990
    r = client.post("/api/v1/caja/turno/cerrar", json={"monto_contado": 26000}, headers=caja_h)
    t = r.json()
    assert r.status_code == 200 and t["estado"] == "cerrado"
    assert t["total_vendido"] == 41980 and t["total_por_medio"] == {"efectivo": 6990, "tarjeta": 34990}
    assert t["efectivo_esperado"] == 26990 and t["diferencia"] == -990
    assert client.post("/api/v1/caja/ventas", headers=caja_h).status_code == 409


def test_no_cierra_turno_con_venta_en_curso(client, caja_h):
    v = nueva_venta(client, caja_h)
    r = client.post("/api/v1/caja/turno/cerrar", json={}, headers=caja_h)
    assert r.status_code == 409 and "en curso" in r.json()["detail"]
    client.post(f"/api/v1/caja/ventas/{v['id_venta']}/cancelar", headers=caja_h)
    assert client.post("/api/v1/caja/turno/cerrar", json={}, headers=caja_h).status_code == 200


def test_ventas_del_turno(client, caja_h):
    nueva_venta(client, caja_h)
    nueva_venta(client, caja_h)
    assert len(client.get("/api/v1/caja/ventas", headers=caja_h).json()) == 2


def test_fechas_en_hora_de_chile(client, caja_h):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P01")
    r = pagar(client, caja_h, v).json()
    leida = client.get(f"/api/v1/caja/ventas/{v['id_venta']}", headers=caja_h).json()
    esperado = datetime.now(ZoneInfo("America/Santiago")).isoformat()[-6:]  # -03:00 en verano, -04:00 en invierno
    for f in (r["fecha_hora"], r["fecha_pago"], leida["fecha_hora"]):
        assert f.endswith(esperado), f


def test_health_informa_zona(client):
    h = client.get("/health").json()
    assert h["zona_horaria"] == "America/Santiago" and h["hora_local"][-6:] in ("-03:00", "-04:00")
