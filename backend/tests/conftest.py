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

# Pruebas rápidas y sin escribir archivos de secreto en el repositorio.
security._ITERACIONES = 1_000
settings.jwt_secret = "secreto-de-pruebas-con-largo-suficiente-para-hs256"
security._CLAVE = None

ADMIN = {"username": "admin", "password": settings.admin_password}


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
    # Sin "with": no se ejecuta el lifespan, así las pruebas no tocan la base de desarrollo.
    yield TestClient(app)
    app.dependency_overrides.clear()


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_h(client) -> dict:
    r = client.post("/api/v1/auth/admin/login", json=ADMIN)
    assert r.status_code == 200, r.text
    return bearer(r.json()["token"])


def terminal_id(client, nombre: str, sucursal: str = "Tienda Demo") -> int:
    for t in client.get("/api/v1/terminales").json():
        if t["nombre"] == nombre and t["sucursal"] == sucursal:
            return t["id_terminal"]
    raise AssertionError(f"terminal {nombre} no encontrado")


def login_caja(client, username="cajero1", pin="1234", terminal="Caja 1") -> dict:
    r = client.post(
        "/api/v1/auth/caja/login",
        json={"username": username, "pin": pin, "id_terminal": terminal_id(client, terminal)},
    )
    assert r.status_code == 200, r.text
    return bearer(r.json()["token"])


@pytest.fixture
def caja_h(client) -> dict:
    """Cajero 1 en Caja 1 con turno abierto (monto inicial $20.000)."""
    h = login_caja(client)
    assert client.post("/api/v1/caja/turno", json={"monto_inicial": 20000}, headers=h).status_code == 201
    return h
