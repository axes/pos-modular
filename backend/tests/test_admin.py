import pytest


def sucursal_demo(client, h) -> int:
    return next(
        s["id_sucursal"]
        for s in client.get("/api/v1/admin/sucursales", headers=h).json()
        if s["nombre"] == "Tienda Demo"
    )


def stock_de(client, h, sid, pid) -> int:
    return next(
        p["stock"]
        for p in client.get(f"/api/v1/admin/sucursales/{sid}/stock", headers=h).json()
        if p["id_producto"] == pid
    )


@pytest.fixture
def feria(client, admin_h) -> int:
    r = client.post(
        "/api/v1/admin/sucursales",
        json={
            "nombre": "Feria del Libro 2027",
            "tipo": "evento",
            "fecha_inicio": "2027-10-20",
            "fecha_fin": "2027-11-05",
            "direccion": "Centro Cultural",
        },
        headers=admin_h,
    )
    assert r.status_code == 201, r.text
    return r.json()["id_sucursal"]


# --- Sucursales y terminales ---------------------------------------------------


def test_crear_sucursal_evento(client, admin_h, feria):
    s = client.get(f"/api/v1/admin/sucursales/{feria}", headers=admin_h).json()
    assert s["tipo"] == "evento" and s["estado"] == "activa" and s["fecha_fin"] == "2027-11-05"


def test_sucursal_nombre_unico_y_fechas_validas(client, admin_h, feria):
    assert (
        client.post("/api/v1/admin/sucursales", json={"nombre": "Feria del Libro 2027"}, headers=admin_h).status_code
        == 409
    )
    r = client.post(
        "/api/v1/admin/sucursales",
        json={"nombre": "X evento", "fecha_inicio": "2027-02-02", "fecha_fin": "2027-01-01"},
        headers=admin_h,
    )
    assert r.status_code == 422


def test_terminales_de_una_sucursal(client, admin_h, feria):
    url = f"/api/v1/admin/sucursales/{feria}/terminales"
    assert client.post(url, json={"nombre": "Caja 1"}, headers=admin_h).status_code == 201
    assert client.post(url, json={"nombre": "Caja 1"}, headers=admin_h).status_code == 409
    assert client.post(url, json={"nombre": "Tótem 1", "tipo": "totem"}, headers=admin_h).status_code == 201
    assert len(client.get(url, headers=admin_h).json()) == 2
    # Mismo nombre en otra sucursal sí se permite (ya existe "Caja 1" en la demo).
    publicos = client.get("/api/v1/terminales").json()
    assert sum(t["nombre"] == "Caja 1" for t in publicos) == 2


def test_cerrar_sucursal_oculta_sus_terminales(client, admin_h, feria):
    client.post(f"/api/v1/admin/sucursales/{feria}/terminales", json={"nombre": "Caja F"}, headers=admin_h)
    r = client.patch(f"/api/v1/admin/sucursales/{feria}", json={"estado": "cerrada"}, headers=admin_h)
    assert r.status_code == 200 and r.json()["estado"] == "cerrada"
    assert "Caja F" not in {t["nombre"] for t in client.get("/api/v1/terminales").json()}


def test_no_cierra_sucursal_con_turno_abierto(client, admin_h, caja_h):
    sid = sucursal_demo(client, admin_h)
    r = client.patch(f"/api/v1/admin/sucursales/{sid}", json={"estado": "cerrada"}, headers=admin_h)
    assert r.status_code == 409 and "turno" in r.json()["detail"]


# --- Usuarios --------------------------------------------------------------------


def test_crear_cajero_con_pin(client, admin_h):
    r = client.post(
        "/api/v1/admin/usuarios",
        json={"username": "Ana", "nombre": "Ana Pérez", "perfil": "cajero", "pin": "4321"},
        headers=admin_h,
    )
    assert r.status_code == 201 and r.json()["username"] == "ana"


@pytest.mark.parametrize("pin", ["12", "1234567", "12ab", None])
def test_pin_invalido(client, admin_h, pin):
    r = client.post(
        "/api/v1/admin/usuarios",
        json={"username": "bad", "nombre": "Bad", "perfil": "cajero", "pin": pin},
        headers=admin_h,
    )
    assert r.status_code == 422


def test_admin_requiere_contrasena_de_8(client, admin_h):
    r = client.post(
        "/api/v1/admin/usuarios",
        json={"username": "jefe", "nombre": "Jefe", "perfil": "administrador", "password": "corta"},
        headers=admin_h,
    )
    assert r.status_code == 422


def test_username_duplicado(client, admin_h):
    r = client.post(
        "/api/v1/admin/usuarios",
        json={"username": "cajero1", "nombre": "Otro", "perfil": "cajero", "pin": "1111"},
        headers=admin_h,
    )
    assert r.status_code == 409


def test_no_se_desactiva_a_si_mismo(client, admin_h):
    me = client.get("/api/v1/admin/yo", headers=admin_h).json()
    r = client.patch(f"/api/v1/admin/usuarios/{me['id_usuario']}", json={"activo": False}, headers=admin_h)
    assert r.status_code == 409


# --- Stock -------------------------------------------------------------------------


def test_stock_inicial_demo_y_disponibilidad(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    stock = {p["id_producto"]: p for p in client.get(f"/api/v1/admin/sucursales/{sid}/stock", headers=admin_h).json()}
    assert stock["P01"]["stock"] == 20 and stock["P01"]["disponibilidad"] == "disponible"
    assert stock["P04"]["disponibilidad"] == "pocas" and stock["P09"]["disponibilidad"] == "agotado"


def test_asignacion_inicial_en_nueva_sucursal(client, admin_h, feria):
    url = f"/api/v1/admin/sucursales/{feria}/stock/ajustes"
    r = client.post(
        url,
        json={
            "tipo": "asignacion_inicial",
            "items": [{"id_producto": "P01", "cantidad": 10}, {"id_producto": "P14", "cantidad": 40}],
        },
        headers=admin_h,
    )
    assert r.status_code == 201 and [m["saldo"] for m in r.json()] == [10, 40]
    assert r.json()[0]["usuario"] == "Administrador Demo"
    assert stock_de(client, admin_h, feria, "P01") == 10
    assert stock_de(client, admin_h, feria, "P02") == 0  # sin asignar


def test_asignacion_inicial_solo_una_vez(client, admin_h, feria):
    url = f"/api/v1/admin/sucursales/{feria}/stock/ajustes"
    body = {"tipo": "asignacion_inicial", "items": [{"id_producto": "P01", "cantidad": 10}]}
    client.post(url, json=body, headers=admin_h)
    r = client.post(url, json=body, headers=admin_h)
    assert r.status_code == 409 and "incremento" in r.json()["detail"]


def test_incremento(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/stock/ajustes",
        json={"tipo": "incremento", "motivo": "reposicion", "items": [{"id_producto": "P09", "cantidad": 12}]},
        headers=admin_h,
    )
    assert r.status_code == 201 and r.json()[0]["cantidad"] == 12
    assert stock_de(client, admin_h, sid, "P09") == 12


def test_decremento_por_dano_con_motivo(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/stock/ajustes",
        json={
            "tipo": "decremento",
            "motivo": "dano",
            "observacion": "Caja aplastada en traslado",
            "items": [{"id_producto": "P01", "cantidad": 2}],
        },
        headers=admin_h,
    )
    assert r.status_code == 201
    m = r.json()[0]
    assert m["cantidad"] == -2 and m["saldo"] == 18 and m["motivo"] == "dano"
    assert m["observacion"] == "Caja aplastada en traslado"


def test_decremento_sin_motivo_rechazado(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/stock/ajustes",
        json={"tipo": "decremento", "items": [{"id_producto": "P01", "cantidad": 1}]},
        headers=admin_h,
    )
    assert r.status_code == 422 and "motivo" in r.json()["detail"]


def test_motivo_otro_requiere_observacion(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/stock/ajustes",
        json={"tipo": "decremento", "motivo": "otro", "items": [{"id_producto": "P01", "cantidad": 1}]},
        headers=admin_h,
    )
    assert r.status_code == 422


def test_decremento_no_deja_stock_negativo_y_es_atomico(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/stock/ajustes",
        json={
            "tipo": "decremento",
            "motivo": "merma",
            "items": [{"id_producto": "P01", "cantidad": 1}, {"id_producto": "P04", "cantidad": 5}],
        },
        headers=admin_h,
    )
    assert r.status_code == 409
    assert stock_de(client, admin_h, sid, "P01") == 20  # la primera línea no se aplicó


def test_ajuste_con_producto_repetido_o_tipo_venta(client, admin_h):
    url = f"/api/v1/admin/sucursales/{sucursal_demo(client, admin_h)}/stock/ajustes"
    rep = {
        "tipo": "incremento",
        "items": [{"id_producto": "P01", "cantidad": 1}, {"id_producto": "P01", "cantidad": 1}],
    }
    assert client.post(url, json=rep, headers=admin_h).status_code == 422
    venta = {"tipo": "venta", "items": [{"id_producto": "P01", "cantidad": 1}]}
    assert client.post(url, json=venta, headers=admin_h).status_code == 422


def test_movimientos_auditables(client, admin_h):
    sid = sucursal_demo(client, admin_h)
    client.post(
        f"/api/v1/admin/sucursales/{sid}/stock/ajustes",
        json={"tipo": "decremento", "motivo": "perdida", "items": [{"id_producto": "P02", "cantidad": 1}]},
        headers=admin_h,
    )
    movs = client.get(
        f"/api/v1/admin/sucursales/{sid}/stock/movimientos", params={"id_producto": "P02"}, headers=admin_h
    ).json()
    assert [m["tipo"] for m in movs] == ["decremento", "asignacion_inicial"]
    solo_dec = client.get(
        f"/api/v1/admin/sucursales/{sid}/stock/movimientos", params={"tipo": "decremento"}, headers=admin_h
    ).json()
    assert len(solo_dec) == 1 and solo_dec[0]["usuario"] == "Administrador Demo"


# --- Ventas y turnos vistos por el administrador ----------------------------------------


def _venta_pagada(client, caja_h, pid="P01", cant=2, medio="tarjeta"):
    v = client.post("/api/v1/caja/ventas", headers=caja_h).json()
    client.post(
        f"/api/v1/caja/ventas/{v['id_venta']}/items", json={"id_producto": pid, "cantidad": cant}, headers=caja_h
    )
    r = client.post(f"/api/v1/caja/ventas/{v['id_venta']}/pagar", json={"medio": medio}, headers=caja_h)
    assert r.json()["estado"] == "pagada"
    return r.json()


def test_admin_ve_ventas_y_resumen_de_sucursal(client, admin_h, caja_h):
    _venta_pagada(client, caja_h)
    _venta_pagada(client, caja_h, "P14", 1, "efectivo")
    sid = sucursal_demo(client, admin_h)
    ventas = client.get("/api/v1/admin/ventas", params={"id_sucursal": sid, "estado": "pagada"}, headers=admin_h).json()
    assert len(ventas) == 2 and ventas[0]["cajero"] == "Cajero Demo 1" and ventas[0]["terminal"] == "Caja 1"
    res = client.get(f"/api/v1/admin/sucursales/{sid}/resumen", headers=admin_h).json()
    assert res["total_vendido"] == 2 * 34990 + 6990 and res["unidades_vendidas"] == 3
    assert res["total_por_medio"] == {"tarjeta": 69980, "efectivo": 6990}


def test_anular_venta_repone_stock(client, admin_h, caja_h):
    v = _venta_pagada(client, caja_h)
    sid = sucursal_demo(client, admin_h)
    assert stock_de(client, admin_h, sid, "P01") == 18
    r = client.post(
        f"/api/v1/admin/ventas/{v['id_venta']}/anular",
        json={"motivo": "Cliente desistió de la compra"},
        headers=admin_h,
    )
    assert r.status_code == 200 and r.json()["estado"] == "anulada"
    assert stock_de(client, admin_h, sid, "P01") == 20
    tipos = [
        m["tipo"]
        for m in client.get(
            f"/api/v1/admin/sucursales/{sid}/stock/movimientos", params={"id_producto": "P01"}, headers=admin_h
        ).json()
    ]
    assert tipos[:2] == ["anulacion_venta", "venta"]
    again = client.post(f"/api/v1/admin/ventas/{v['id_venta']}/anular", json={"motivo": "otra vez"}, headers=admin_h)
    assert again.status_code == 409


def test_anular_requiere_motivo(client, admin_h, caja_h):
    v = _venta_pagada(client, caja_h)
    r = client.post(f"/api/v1/admin/ventas/{v['id_venta']}/anular", json={"motivo": "x"}, headers=admin_h)
    assert r.status_code == 422


def test_admin_lista_turnos(client, admin_h, caja_h):
    turnos = client.get("/api/v1/admin/turnos", params={"estado": "abierto"}, headers=admin_h).json()
    assert len(turnos) == 1 and turnos[0]["cajero"] == "Cajero Demo 1" and turnos[0]["monto_inicial"] == 20000


def test_filtro_por_dia_usa_hora_de_chile(client, admin_h, caja_h, db_session):
    """Una venta a las 23:30 del 8-dic en Santiago (02:30 UTC del 9-dic) pertenece al 8-dic."""
    from datetime import datetime, timezone

    from app.models import Venta

    v = _venta_pagada(client, caja_h)
    with db_session() as s:
        s.get(Venta, v["id_venta"]).fecha_hora = datetime(2026, 12, 9, 2, 30, tzinfo=timezone.utc)
        s.commit()
    dia8 = client.get("/api/v1/admin/ventas", params={"desde": "2026-12-08", "hasta": "2026-12-08"}, headers=admin_h)
    dia9 = client.get("/api/v1/admin/ventas", params={"desde": "2026-12-09", "hasta": "2026-12-09"}, headers=admin_h)
    assert [x["id_venta"] for x in dia8.json()] == [v["id_venta"]] and dia9.json() == []
    assert dia8.json()[0]["fecha_hora"].startswith("2026-12-08T23:30")
