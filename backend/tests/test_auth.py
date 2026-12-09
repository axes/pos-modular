from tests.conftest import ADMIN, bearer, terminal_id


def test_terminales_publicos_de_la_sucursal_demo(client):
    nombres = {t["nombre"] for t in client.get("/api/v1/terminales").json()}
    assert nombres == {"Caja 1", "Caja 2", "Tótem 1"}


def test_login_admin(client):
    r = client.post("/api/v1/auth/admin/login", json=ADMIN)
    assert r.status_code == 200 and r.json()["usuario"]["perfil"] == "administrador"


def test_login_admin_incorrecto(client):
    r = client.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "mala"})
    assert r.status_code == 401 and r.json()["detail"] == "Usuario o contraseña incorrectos"


def test_cajero_no_entra_como_admin(client):
    r = client.post("/api/v1/auth/admin/login", json={"username": "cajero1", "password": "1234"})
    assert r.status_code == 401


def test_login_cajero_con_pin(client):
    r = client.post(
        "/api/v1/auth/caja/login",
        json={"username": "cajero1", "pin": "1234", "id_terminal": terminal_id(client, "Caja 1")},
    )
    body = r.json()
    assert r.status_code == 200 and body["terminal"]["nombre"] == "Caja 1"
    assert body["sucursal"]["nombre"] == "Tienda Demo"


def test_pin_incorrecto(client):
    r = client.post(
        "/api/v1/auth/caja/login",
        json={"username": "cajero1", "pin": "0000", "id_terminal": terminal_id(client, "Caja 1")},
    )
    assert r.status_code == 401


def test_admin_no_entra_como_cajero(client):
    r = client.post(
        "/api/v1/auth/caja/login",
        json={"username": "admin", "pin": "1234", "id_terminal": terminal_id(client, "Caja 1")},
    )
    assert r.status_code == 401


def test_cajero_no_inicia_en_totem(client):
    r = client.post(
        "/api/v1/auth/caja/login",
        json={"username": "cajero1", "pin": "1234", "id_terminal": terminal_id(client, "Tótem 1")},
    )
    assert r.status_code == 409


def test_bloqueo_tras_5_intentos(client):
    for _ in range(5):
        client.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "x"})
    r = client.post("/api/v1/auth/admin/login", json=ADMIN)
    assert r.status_code == 401 and "intentos" in r.json()["detail"]


def test_rutas_protegidas(client, admin_h):
    assert client.get("/api/v1/admin/sucursales").status_code == 401
    assert client.get("/api/v1/caja/sesion").status_code == 401
    assert client.get("/api/v1/admin/sucursales", headers=bearer("token-falso")).status_code == 401
    assert client.get("/api/v1/caja/sesion", headers=admin_h).status_code == 403


def test_cajero_no_accede_a_admin(client):
    from tests.conftest import login_caja

    h = login_caja(client)
    assert client.get("/api/v1/admin/sucursales", headers=h).status_code == 403


def test_usuario_desactivado_pierde_acceso(client, admin_h):
    from tests.conftest import login_caja

    h = login_caja(client)
    uid = next(
        u["id_usuario"]
        for u in client.get("/api/v1/admin/usuarios", headers=admin_h).json()
        if u["username"] == "cajero1"
    )
    client.patch(f"/api/v1/admin/usuarios/{uid}", json={"activo": False}, headers=admin_h)
    assert client.get("/api/v1/caja/sesion", headers=h).status_code == 401
