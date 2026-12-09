from app.seed import seed


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["estado"] == "ok"


def test_catalogo_publico_16_productos_y_5_categorias(client):
    assert len(client.get("/api/v1/productos").json()) == 16
    cats = client.get("/api/v1/categorias").json()
    assert [c["id_categoria"] for c in cats] == ["estrategia", "familiares", "cartas", "infantil", "accesorios"]


def test_catalogo_publico_no_expone_stock(client):
    p = client.get("/api/v1/productos/P01").json()
    assert p["precio"] == 34990 and "stock" not in p


def test_busqueda_por_nombre_y_sku(client):
    assert [p["sku"] for p in client.get("/api/v1/productos", params={"q": "DADOS"}).json()] == ["JM-5002"]
    r = client.get("/api/v1/productos", params={"q": "jm-40"}).json()
    assert {p["id_producto"] for p in r} == {"P10", "P11", "P12"}
    assert client.get("/api/v1/productos", params={"q": "zzz"}).json() == []


def test_filtro_por_categoria(client):
    r = client.get("/api/v1/productos", params={"categoria": "cartas"}).json()
    assert {p["id_producto"] for p in r} == {"P08", "P09"}


def test_lectura_codigo_de_barras(client):
    assert client.get("/api/v1/productos/sku/jm-5002").json()["nombre"] == "Set de dados poliédricos"
    assert client.get("/api/v1/productos/sku/XX-0000").status_code == 404
    assert client.get("/api/v1/productos/P99").status_code == 404


def test_seed_es_idempotente(db_session):
    with db_session() as s:
        assert seed(s) is False
