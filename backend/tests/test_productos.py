from app.seed import seed


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["estado"] == "ok"


def test_lista_16_productos_y_5_categorias(client):
    assert len(client.get("/api/v1/productos").json()) == 16
    cats = client.get("/api/v1/categorias").json()
    assert [c["id_categoria"] for c in cats] == ["estrategia", "familiares", "cartas", "infantil", "accesorios"]


def test_precio_en_clp_entero(client):
    p = client.get("/api/v1/productos/P01").json()
    assert p["precio"] == 34990 and isinstance(p["precio"], int)


def test_busqueda_por_nombre_sin_distinguir_mayusculas(client):
    r = client.get("/api/v1/productos", params={"q": "DADOS"}).json()
    assert [p["sku"] for p in r] == ["JM-5002"]


def test_busqueda_por_sku_parcial(client):
    r = client.get("/api/v1/productos", params={"q": "jm-40"}).json()
    assert {p["id_producto"] for p in r} == {"P10", "P11", "P12"}


def test_busqueda_sin_resultados(client):
    assert client.get("/api/v1/productos", params={"q": "zzz"}).json() == []


def test_filtro_por_categoria(client):
    r = client.get("/api/v1/productos", params={"categoria": "cartas"}).json()
    assert {p["id_producto"] for p in r} == {"P08", "P09"}


def test_solo_vendibles_excluye_agotados(client):
    r = client.get("/api/v1/productos", params={"solo_vendibles": True}).json()
    assert len(r) == 15 and "P09" not in {p["id_producto"] for p in r}


def test_lectura_codigo_de_barras(client):
    r = client.get("/api/v1/productos/sku/jm-5002")
    assert r.status_code == 200 and r.json()["nombre"] == "Set de dados poliédricos"


def test_codigo_inexistente_404(client):
    r = client.get("/api/v1/productos/sku/XX-0000")
    assert r.status_code == 404


def test_producto_inexistente_404(client):
    assert client.get("/api/v1/productos/P99").status_code == 404


def test_seed_es_idempotente(db_session):
    with db_session() as s:
        assert seed(s) is False
