from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import montar_frontend, resolver_frontend
from app.routers import health, productos


def test_resolver_frontend_requiere_index(tmp_path):
    assert resolver_frontend(str(tmp_path)) is None
    (tmp_path / "index.html").write_text("x")
    assert resolver_frontend(str(tmp_path)) == tmp_path


def test_servidor_publica_frontend_y_api(tmp_path, db_session):
    (tmp_path / "index.html").write_text("<!doctype html><title>POS Modular</title>")
    app = FastAPI()
    app.include_router(health.router)
    app.include_router(productos.router)
    montar_frontend(app, tmp_path)

    def _db():
        with db_session() as s:
            yield s

    app.dependency_overrides[get_db] = _db
    c = TestClient(app)
    assert "POS Modular" in c.get("/").text
    assert c.get("/api/v1/productos/P01").json()["sku"] == "JM-1001"
    assert c.get("/health").json()["estado"] == "ok"


def test_rutas_de_la_interfaz_devuelven_index(tmp_path, db_session):
    (tmp_path / "index.html").write_text("<!doctype html><title>POS Modular</title>")
    (tmp_path / "app.js").write_text("x")
    app = FastAPI()
    app.include_router(health.router)
    montar_frontend(app, tmp_path)
    c = TestClient(app)
    assert "POS Modular" in c.get("/admin").text and "POS Modular" in c.get("/admin/ventas").text
    assert c.get("/app.js").text == "x"
    assert c.get("/no-existe.js").status_code == 404
    assert c.get("/api/v1/nada").status_code == 404
