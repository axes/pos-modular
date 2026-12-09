from tests.conftest import ADMIN, PIN_AUT, bearer, caja_id, login_caja


def _login(client, u="cajero1", pin="1234"):
    return client.post("/api/v1/auth/caja/login", json={"username": u, "pin": pin})


def test_login_admin_y_error(client):
    assert client.post("/api/v1/auth/admin/login", json=ADMIN).status_code == 200
    r = client.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "mala"})
    assert r.status_code == 401


def test_cajero_login_luego_elige_sucursal_y_caja(client):
    r = _login(client)
    assert r.status_code == 200
    hb = bearer(r.json()["token"])
    ops = client.get("/api/v1/caja/opciones", headers=hb).json()
    demo = next(s for s in ops["sucursales"] if s["nombre"] == "Tienda Demo")
    assert [c["nombre"] for c in demo["cajas"]] == ["Caja 1", "Caja 2"]  # el tótem no aparece
    # Sin caja elegida no puede vender
    assert client.post("/api/v1/caja/ventas", headers=hb).status_code == 409
    r = client.post("/api/v1/caja/seleccionar", json={"id_terminal": demo["cajas"][0]["id_terminal"]}, headers=hb)
    assert r.json()["sucursal"]["nombre"] == "Tienda Demo" and r.json()["terminal"]["nombre"] == "Caja 1"


def test_pin_incorrecto_y_bloqueo(client):
    for _ in range(5):
        assert _login(client, pin="0000").status_code == 401
    r = _login(client)
    assert r.status_code == 401 and "intentos" in r.json()["detail"]


def test_admin_no_entra_a_caja_ni_cajero_a_admin(client, admin_h):
    assert _login(client, "admin", "1234").status_code == 401
    h = login_caja(client)
    assert client.get("/api/v1/admin/sucursales", headers=h).status_code == 403
    assert client.get("/api/v1/caja/opciones", headers=admin_h).status_code == 403


def test_caja_en_uso_por_otro_cajero(client, caja_h):
    hb = bearer(_login(client, "cajero2", "5678").json()["token"])
    cid = caja_id(client, hb, "Caja 1")
    ops = client.get("/api/v1/caja/opciones", headers=hb).json()
    c1 = next(c for s in ops["sucursales"] for c in s["cajas"] if c["id_terminal"] == cid)
    assert c1["en_uso_por"] == "Cajero Demo 1"
    r = client.post("/api/v1/caja/seleccionar", json={"id_terminal": cid}, headers=hb)
    assert r.status_code == 409 and "en uso" in r.json()["detail"]


def test_cajero_con_turno_no_elige_otra_caja(client, caja_h):
    hb = bearer(_login(client).json()["token"])
    r = client.post("/api/v1/caja/seleccionar", json={"id_terminal": caja_id(client, hb, "Caja 2")}, headers=hb)
    assert r.status_code == 409 and "Caja 1" in r.json()["detail"]


def test_sin_token(client):
    assert client.get("/api/v1/admin/sucursales").status_code == 401
    assert client.get("/api/v1/caja/sesion").status_code == 401
    assert client.get("/api/v1/admin/sucursales", headers=bearer("x")).status_code == 401


def test_pin_cajero_es_de_4_digitos_y_lo_cambia_un_admin(client, admin_h):
    usuarios = client.get("/api/v1/admin/usuarios", headers=admin_h).json()
    uid = next(u["id_usuario"] for u in usuarios if u["username"] == "cajero1")
    assert client.patch(f"/api/v1/admin/usuarios/{uid}", json={"pin": "12345"}, headers=admin_h).status_code == 422
    assert client.patch(f"/api/v1/admin/usuarios/{uid}", json={"pin": "9090"}, headers=admin_h).status_code == 200
    assert _login(client, pin="1234").status_code == 401
    assert _login(client, pin="9090").status_code == 200


def test_pin_autorizacion_vigencia_y_rotacion(client, admin_h):
    yo = client.get("/api/v1/admin/yo", headers=admin_h).json()
    assert yo["pin_autorizacion_vence"] is not None
    r = client.post("/api/v1/admin/yo/pin-autorizacion", json={"pin": PIN_AUT}, headers=admin_h)
    assert r.status_code == 409  # debe rotarse: no puede repetir el anterior
    assert client.post("/api/v1/admin/yo/pin-autorizacion", json={"pin": "12"}, headers=admin_h).status_code == 422


def test_usuario_desactivado_pierde_acceso(client, admin_h):
    h = login_caja(client)
    uid = next(
        u["id_usuario"]
        for u in client.get("/api/v1/admin/usuarios", headers=admin_h).json()
        if u["username"] == "cajero1"
    )
    client.patch(f"/api/v1/admin/usuarios/{uid}", json={"activo": False}, headers=admin_h)
    assert client.get("/api/v1/caja/sesion", headers=h).status_code == 401
