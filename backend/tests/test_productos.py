from app.seed import seed


def test_health(client):
    h = client.get("/health").json()
    assert h["estado"] == "ok" and h["zona_horaria"] == "America/Santiago"


def test_catalogo_publico(client):
    assert len(client.get("/api/v1/productos").json()) == 16
    assert len(client.get("/api/v1/categorias").json()) == 5
    p = client.get("/api/v1/productos/P01").json()
    assert p["codigo_barras"] == "7800000000001" and "stock" not in p


def test_busqueda_por_nombre_sku_y_barras(client):
    assert [p["sku"] for p in client.get("/api/v1/productos", params={"q": "DADOS"}).json()] == ["JM-5002"]
    assert [p["sku"] for p in client.get("/api/v1/productos", params={"q": "7800000000014"}).json()] == ["JM-5002"]


def test_lector_busca_barras_y_luego_sku(client):
    assert client.get("/api/v1/productos/codigo/7800000000014").json()["sku"] == "JM-5002"
    assert client.get("/api/v1/productos/codigo/jm-5002").json()["sku"] == "JM-5002"
    assert client.get("/api/v1/productos/codigo/000").status_code == 404


def test_seed_idempotente(db_session):
    with db_session() as s:
        assert seed(s) is False
