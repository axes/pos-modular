import pytest


@pytest.fixture
def caja(client):
    r = client.post("/api/v1/cajas", json={"terminal": "Caja 1", "id_usuario": 1})
    assert r.status_code == 201
    return r.json()


@pytest.fixture
def venta(client, caja):
    r = client.post("/api/v1/ventas", json={"id_caja": caja["id_caja"]})
    assert r.status_code == 201
    return r.json()


def add(client, v, **body):
    return client.post(f"/api/v1/ventas/{v['id_venta']}/items", json=body)


# --- Caja -------------------------------------------------------------------


def test_abrir_caja(caja):
    assert caja["estado"] == "abierta" and caja["terminal"] == "Caja 1" and caja["fecha_cierre"] is None


def test_no_se_abren_dos_cajas_en_el_mismo_terminal(client, caja):
    r = client.post("/api/v1/cajas", json={"terminal": "Caja 1"})
    assert r.status_code == 409


def test_terminales_distintos_pueden_tener_caja_abierta(client, caja):
    assert client.post("/api/v1/cajas", json={"terminal": "Caja 2"}).status_code == 201
    abiertas = client.get("/api/v1/cajas", params={"estado": "abierta"}).json()
    assert {c["terminal"] for c in abiertas} == {"Caja 1", "Caja 2"}


def test_abrir_caja_con_usuario_inexistente(client):
    assert client.post("/api/v1/cajas", json={"terminal": "X", "id_usuario": 999}).status_code == 404


def test_cerrar_caja_y_reabrir(client, caja):
    r = client.post(f"/api/v1/cajas/{caja['id_caja']}/cerrar")
    assert r.status_code == 200 and r.json()["estado"] == "cerrada" and r.json()["fecha_cierre"]
    assert client.post(f"/api/v1/cajas/{caja['id_caja']}/cerrar").status_code == 409
    assert client.post("/api/v1/cajas", json={"terminal": "Caja 1"}).status_code == 201


def test_no_cierra_con_ventas_en_curso(client, caja, venta):
    r = client.post(f"/api/v1/cajas/{caja['id_caja']}/cerrar")
    assert r.status_code == 409 and "en curso" in r.json()["detail"]
    client.post(f"/api/v1/ventas/{venta['id_venta']}/cancelar")
    assert client.post(f"/api/v1/cajas/{caja['id_caja']}/cerrar").status_code == 200


def test_resumen_caja(client, caja, venta):
    r = client.get(f"/api/v1/cajas/{caja['id_caja']}").json()
    assert r["ventas_por_estado"]["abierta"] == 1 and r["total_pagado"] == 0


# --- Venta ------------------------------------------------------------------


def test_crear_venta_vacia(venta):
    assert venta["estado"] == "abierta" and venta["total"] == 0 and venta["detalles"] == []
    assert venta["numero"].startswith("V-")


def test_no_vende_con_caja_cerrada(client, caja):
    client.post(f"/api/v1/cajas/{caja['id_caja']}/cerrar")
    assert client.post("/api/v1/ventas", json={"id_caja": caja["id_caja"]}).status_code == 409


def test_venta_con_caja_inexistente(client):
    assert client.post("/api/v1/ventas", json={"id_caja": 999}).status_code == 404


def test_origen_invalido(client, caja):
    assert client.post("/api/v1/ventas", json={"id_caja": caja["id_caja"], "origen": "web"}).status_code == 422


def test_total_calculado_en_servidor(client, venta):
    add(client, venta, id_producto="P01")  # 34.990
    r = add(client, venta, id_producto="P14", cantidad=2).json()  # 2 × 6.990
    assert r["total"] == 34990 + 13980 and r["cantidad_items"] == 3
    assert {d["id_producto"]: d["subtotal"] for d in r["detalles"]} == {"P01": 34990, "P14": 13980}


def test_agregar_mismo_producto_suma_unidades(client, venta):
    add(client, venta, id_producto="P08")
    r = add(client, venta, id_producto="P08").json()
    assert len(r["detalles"]) == 1 and r["detalles"][0]["cantidad"] == 2 and r["total"] == 2 * 12990


def test_agregar_por_codigo_de_barras(client, venta):
    r = add(client, venta, sku="jm-5002").json()
    assert r["detalles"][0]["id_producto"] == "P14"


def test_requiere_id_o_sku_pero_no_ambos(client, venta):
    assert add(client, venta).status_code == 422
    assert add(client, venta, id_producto="P01", sku="JM-1001").status_code == 422


def test_producto_agotado_no_se_vende(client, venta):
    r = add(client, venta, id_producto="P09")
    assert r.status_code == 409 and "agotado" in r.json()["detail"]


def test_producto_inexistente(client, venta):
    assert add(client, venta, id_producto="P99").status_code == 404
    assert add(client, venta, sku="XX-1").status_code == 404


def test_maximo_9_unidades(client, venta):
    assert add(client, venta, id_producto="P01", cantidad=9).status_code == 200
    assert add(client, venta, id_producto="P01").status_code == 409
    assert add(client, venta, id_producto="P02", cantidad=10).status_code == 422


def test_fijar_cantidad_y_eliminar(client, venta):
    add(client, venta, id_producto="P01")
    url = f"/api/v1/ventas/{venta['id_venta']}/items/P01"
    r = client.put(url, json={"cantidad": 3}).json()
    assert r["total"] == 3 * 34990
    r = client.put(url, json={"cantidad": 0}).json()
    assert r["detalles"] == [] and r["total"] == 0


def test_quitar_item(client, venta):
    add(client, venta, id_producto="P01")
    add(client, venta, id_producto="P13")
    r = client.delete(f"/api/v1/ventas/{venta['id_venta']}/items/P01").json()
    assert [d["id_producto"] for d in r["detalles"]] == ["P13"] and r["total"] == 3990


def test_modificar_item_que_no_esta(client, venta):
    r = client.put(f"/api/v1/ventas/{venta['id_venta']}/items/P05", json={"cantidad": 2})
    assert r.status_code == 404


def test_precio_se_congela_al_agregar(client, venta, db_session):
    from app.models import Producto

    add(client, venta, id_producto="P01")
    with db_session() as s:
        s.get(Producto, "P01").precio = 99990
        s.commit()
    r = add(client, venta, id_producto="P01").json()
    assert r["detalles"][0]["precio_unitario"] == 34990 and r["total"] == 2 * 34990


def test_cancelar_venta_y_no_editar(client, venta):
    add(client, venta, id_producto="P01")
    r = client.post(f"/api/v1/ventas/{venta['id_venta']}/cancelar")
    assert r.status_code == 200 and r.json()["estado"] == "cancelada"
    assert add(client, venta, id_producto="P02").status_code == 409
    assert client.post(f"/api/v1/ventas/{venta['id_venta']}/cancelar").status_code == 409


def test_listar_ventas_por_caja_y_estado(client, caja, venta):
    otra = client.post("/api/v1/ventas", json={"id_caja": caja["id_caja"], "origen": "totem"}).json()
    client.post(f"/api/v1/ventas/{otra['id_venta']}/cancelar")
    todas = client.get("/api/v1/ventas", params={"id_caja": caja["id_caja"]}).json()
    abiertas = client.get("/api/v1/ventas", params={"estado": "abierta"}).json()
    assert len(todas) == 2 and [v["id_venta"] for v in abiertas] == [venta["id_venta"]]


def test_venta_inexistente(client):
    assert client.get("/api/v1/ventas/999").status_code == 404


def test_dos_terminales_ven_las_mismas_ventas(client, caja):
    """Sincronización: lo registrado desde Caja 2 es visible para cualquier terminal."""
    c2 = client.post("/api/v1/cajas", json={"terminal": "Caja 2"}).json()
    v2 = client.post("/api/v1/ventas", json={"id_caja": c2["id_caja"]}).json()
    add(client, v2, id_producto="P05")
    assert client.get(f"/api/v1/ventas/{v2['id_venta']}").json()["total"] == 19990
    assert client.get(f"/api/v1/cajas/{c2['id_caja']}").json()["ventas_por_estado"]["abierta"] == 1
