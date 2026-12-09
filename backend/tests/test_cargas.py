from io import BytesIO

from openpyxl import Workbook, load_workbook


def xlsx(filas) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["SKU", "Nombre Producto", "Cantidad", "Precio Normal", "Precio Evento"])
    for f in filas:
        ws.append(f)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _feria(client, h):
    return client.post("/api/v1/admin/sucursales", json={"nombre": "Evento Colegio"}, headers=h).json()["id_sucursal"]


def _subir(client, h, sid, contenido, accion="previsualizar", **data):
    return client.post(
        f"/api/v1/admin/sucursales/{sid}/cargas/{accion}",
        files={"archivo": ("carga.xlsx", contenido, "application/octet-stream")},
        data=data,
        headers=h,
    )


def test_plantilla(client, admin_h):
    r = client.get("/api/v1/admin/cargas/plantilla", headers=admin_h)
    ws = load_workbook(BytesIO(r.content)).active
    assert [c.value for c in ws[1]] == ["SKU", "Nombre Producto", "Cantidad", "Precio Normal", "Precio Evento"]


def test_previsualizar_detecta_errores_y_avisos(client, admin_h):
    sid = _feria(client, admin_h)
    contenido = xlsx(
        [
            ["JM-1001", "Aventureros del Valle", 10, 34990, 29990],
            ["JM-5002", "Dados (nombre distinto)", 30, 6990, None],
            ["NO-EXISTE", "X", 1, 100, None],
            ["JM-2001", "Carrera de Tortugas", "diez", 19990, None],
            ["JM-2002", "Picnic", 5, 20000, 25000],
            ["JM-1001", "Repetido", 1, 1, None],
        ]
    )
    r = _subir(client, admin_h, sid, contenido).json()
    det = {d["fila"]: d for d in r["detalle"]}
    assert r["con_errores"] == 4 and not r["aplicado"]
    assert det[2]["accion"] == "asignacion_inicial" and det[2]["errores"] == []
    assert "Nombre distinto" in det[3]["avisos"][0]
    assert "no existe" in det[4]["errores"][0]
    assert "no es un número" in det[5]["errores"][0]
    assert "mayor que el precio normal" in det[6]["errores"][0]
    assert "repetido" in det[7]["errores"][0]
    assert _subir(client, admin_h, sid, contenido, "confirmar").status_code == 422


def test_confirmar_carga_stock_y_precios(client, admin_h):
    sid = _feria(client, admin_h)
    contenido = xlsx([["JM-1001", "Aventureros del Valle", 10, 34990, 29990], ["jm-5002", "", 30, 6990, None]])
    r = _subir(client, admin_h, sid, contenido, "confirmar", documento_referencia="GD-555").json()
    assert r["aplicado"] and r["unidades"] == 40 and r["id_carga"]
    s = {p["sku"]: p for p in client.get(f"/api/v1/admin/sucursales/{sid}/surtido", headers=admin_h).json()}
    assert s["JM-1001"]["stock"] == 10 and s["JM-1001"]["precio"] == 29990 and s["JM-5002"]["precio"] == 6990
    movs = client.get(f"/api/v1/admin/sucursales/{sid}/stock/movimientos", headers=admin_h).json()
    assert {m["documento_referencia"] for m in movs} == {"GD-555"} and {m["tipo"] for m in movs} == {
        "asignacion_inicial"
    }
    # Segunda carga del mismo producto = incremento
    r2 = _subir(client, admin_h, sid, xlsx([["JM-1001", "", 5, None, None]]), "confirmar").json()
    assert r2["detalle"][0]["accion"] == "incremento" and r2["detalle"][0]["stock_resultante"] == 15


def test_csv_con_punto_y_coma_y_precios_con_formato(client, admin_h):
    sid = _feria(client, admin_h)
    csv = "SKU;Nombre Producto;Cantidad;Precio Normal;Precio Evento\nJM-1002;Ruta;4;$29.990;$25.990\n"
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/cargas/confirmar",
        files={"archivo": ("c.csv", csv.encode(), "text/csv")},
        headers=admin_h,
    ).json()
    assert r["aplicado"] and r["detalle"][0]["precio_normal"] == 29990 and r["detalle"][0]["precio_evento"] == 25990


def test_formato_no_soportado(client, admin_h):
    sid = _feria(client, admin_h)
    r = client.post(
        f"/api/v1/admin/sucursales/{sid}/cargas/previsualizar",
        files={"archivo": ("c.txt", b"x", "text/plain")},
        headers=admin_h,
    )
    assert r.status_code == 422
