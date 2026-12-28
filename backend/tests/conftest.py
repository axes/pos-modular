import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.security as security
from app.config import settings
from app.db import Base, get_db, make_engine
from app.main import app
from app.seed import seed
from app.services import auth

# Pruebas rápidas, sin escribir secretos en el repositorio y sin integraciones reales.
security._ITERACIONES = 1_000
settings.jwt_secret = "secreto-de-pruebas-con-largo-suficiente-para-hs256"
security._CLAVE = None
settings.blueline_url_folio = ""
settings.blueline_url_ted = ""
settings.softland_write_url = ""
settings.softland_token = ""
settings.softland_base = "prueba"

ADMIN = {"username": "admin", "password": settings.admin_password}
PIN_AUT = "2468"


@pytest.fixture(autouse=True)
def _media(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_dir", str(tmp_path / "media"))


@pytest.fixture
def db_session():
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with Session() as s:
        seed(s)
    auth.reiniciar_bloqueos()
    yield Session
    engine.dispose()


@pytest.fixture
def client(db_session):
    def _get_db():
        with db_session() as s:
            yield s

    app.dependency_overrides[get_db] = _get_db
    yield TestClient(app)  # sin "with": no corre el lifespan (ni la cola en segundo plano)
    app.dependency_overrides.clear()


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_h(client) -> dict:
    r = client.post("/api/v1/auth/admin/login", json=ADMIN)
    assert r.status_code == 200, r.text
    h = bearer(r.json()["token"])
    assert client.post("/api/v1/admin/yo/pin-autorizacion", json={"pin": PIN_AUT}, headers=h).status_code == 200
    return h


def caja_id(client, h_base, nombre="Caja 1", sucursal="Tienda Demo") -> int:
    ops = client.get("/api/v1/caja/opciones", headers=h_base).json()
    s = next(s for s in ops["sucursales"] if s["nombre"] == sucursal)
    return next(c["id_terminal"] for c in s["cajas"] if c["nombre"] == nombre)


def login_caja(client, username="cajero1", pin="1234", caja="Caja 1", sucursal="Tienda Demo") -> dict:
    r = client.post("/api/v1/auth/caja/login", json={"username": username, "pin": pin})
    assert r.status_code == 200, r.text
    hb = bearer(r.json()["token"])
    r = client.post("/api/v1/caja/seleccionar", json={"id_terminal": caja_id(client, hb, caja, sucursal)}, headers=hb)
    assert r.status_code == 200, r.text
    return bearer(r.json()["token"])


@pytest.fixture
def caja_h(client) -> dict:
    """Cajero 1 en Caja 1 de la Tienda Demo con la caja iniciada (sin monto inicial)."""
    h = login_caja(client)
    assert client.post("/api/v1/caja/turno", json={}, headers=h).status_code == 201
    return h


# --- Ayudas de venta ---------------------------------------------------------------------


def nueva_venta(client, h):
    r = client.post("/api/v1/caja/ventas", headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def add(client, h, v, **body):
    return client.post(f"/api/v1/caja/ventas/{v['id_venta']}/items", json=body, headers=h)


def pagar_tarjeta(client, h, v, codigo="TBK-0001", **extra):
    return client.post(
        f"/api/v1/caja/ventas/{v['id_venta']}/pagar",
        json={"medio": "tarjeta", "codigo_transaccion": codigo, **extra},
        headers=h,
    )


def venta_pagada(client, h, items=(("P02", 1),), codigo="TBK-0001"):
    v = nueva_venta(client, h)
    for pid, n in items:
        assert add(client, h, v, id_producto=pid, cantidad=n).status_code == 200
    r = pagar_tarjeta(client, h, v, codigo)
    assert r.status_code == 200, r.text
    return r.json()
