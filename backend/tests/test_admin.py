import pytest

from tests.conftest import add, login_caja, nueva_venta, pagar_tarjeta, venta_pagada


def sid_demo(client, h):
    return next(
        s["id_sucursal"]
        for s in client.get("/api/v1/admin/sucursales", headers=h).json()
        if s["nombre"] == "Tienda Demo"
    )


def surtido(client, h, sid):
    return {p["id_producto"]: p for p in client.get(f"/api/v1/admin/sucursales/{sid}/surtido", headers=h).json()}


@pytest.fixture
def feria(client, admin_h) -> int:
    r = client.post(
        "/api/v1/admin/sucursales",
        json={
            "nombre": "Colegio San José 2026",
            "tipo": "evento",
            "fecha_inicio": "2026-12-12",
            "fecha_fin": "2026-12-13",
            "erp_cod_bodega": "EVE2",
        },
        headers=admin_h,
    )
    assert r.status_code == 201, r.text
    return r.json()["id_sucursal"]


# --- Sucursales, copia y cajas --------------------------------------------------------------


def test_sucursal_nueva_parte_vacia_y_permite_sin_stock(client, admin_h, feria):
    s = client.get(f"/api/v1/admin/sucursales/{feria}", headers=admin_h).json()
    assert s["permitir_venta_sin_stock"] is True and s["erp_cod_bodega"] == "EVE2"
    assert surtido(client, admin_h, feria) == {}


def test_copiar_configuracion_de_evento_anterior(client, admin_h):
    demo = sid_demo(client, admin_h)
    r = client.post(
        "/api/v1/admin/sucursales", json={"nombre": "Feria del Libro 2027", "copiar_de": demo}, headers=admin_h
    )
    nueva = r.json()
    assert r.status_code == 201 and nueva["id_sucursal_origen"] == demo
    s = surtido(client, admin_h, nueva["id_sucursal"])
    assert len(s) == 16 and all(p["stock"] == 0 for p in s.values())  # el stock no se copia
    assert s["P01"]["precio_evento"] == 29990  # los precios sí
    cajas = client.get(f"/api/v1/admin/sucursales/{nueva['id_sucursal']}/terminales", headers=admin_h).json()
    assert {c["nombre"] for c in cajas} == {"Caja 1", "Caja 2", "Tótem 1"}


def test_validaciones_sucursal(client, admin_h, feria):
    assert (
        client.post("/api/v1/admin/sucursales", json={"nombre": "Colegio San José 2026"}, headers=admin_h).status_code
        == 409
    )
    r = client.post(
        "/api/v1/admin/sucursales",
        json={"nombre": "X1", "fecha_inicio": "2027-02-02", "fecha_fin": "2027-01-01"},
        headers=admin_h,
    )
    assert r.status_code == 422


def test_cerrar_sucursal(client, admin_h, caja_h):
    sid = sid_demo(client, admin_h)
    r = client.patch(f"/api/v1/admin/sucursales/{sid}", json={"estado": "cerrada"}, headers=admin_h)
    assert r.status_code == 409 and "turno" in r.json()["detail"]


# --- Catálogo maestro ------------------------------------------------------------------------


def test_crear_producto_y_categoria(client, admin_h):
    assert (
        client.post("/api/v1/admin/categorias", json={"nombre": "Rol"}, headers=admin_h).json()["id_categoria"] == "rol"
    )
    r = client.post(
        "/api/v1/admin/productos",
        json={
            "sku": "jdm-rol-01",
            "nombre": "Manual de Rol",
            "id_categoria": "rol",
            "codigo_barras": "8436017220001",
            "precio": 39990,
        },
        headers=admin_h,
    )
    assert r.status_code == 201 and r.json()["sku"] == "JDM-ROL-01"
    dup = client.post(
        "/api/v1/admin/productos",
        json={"sku": "X-2", "nombre": "Otro", "codigo_barras": "8436017220001"},
        headers=admin_h,
    )
    assert dup.status_code == 409
    r = client.post(
        "/api/v1/admin/productos", json={"sku": "X-3", "nombre": "Otro", "id_categoria": "nada"}, headers=admin_h
    )
    assert r.status_code == 404


def test_subir_imagen(client, admin_h):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    r = client.post(
        "/api/v1/admin/productos/P01/imagen", files={"archivo": ("a.png", png, "image/png")}, headers=admin_h
    )
    assert r.status_code == 200 and r.json()["imagen_url"].startswith("/media/P01-")
    from pathlib import Path

    from app.config import settings

    assert (Path(settings.media_dir) / r.json()["imagen_url"].removeprefix("/media/")).read_bytes() == png
    falso = client.post(
        "/api/v1/admin/productos/P01/imagen", files={"archivo": ("a.png", b"hola", "image/png")}, headers=admin_h
    )
    assert falso.status_code == 422


def test_importar_maestro_csv(client, admin_h):
    csv = (
        "SKU;Nombre;Categoría;Código de barras;Precio\nJM-1001;Aventureros del Valle (2ª ed.);Estrategia;;35990\n"
        "NUEVO-1;Juego Nuevo;Novedades;8400000000009;19990\n"
    )
    previa = client.post(
        "/api/v1/admin/productos/importar", files={"archivo": ("m.csv", csv.encode(), "text/csv")}, headers=admin_h
    ).json()
    assert previa["crear"] == 1 and previa["actualizar"] == 1 and not previa["aplicado"]
    assert "se creará" in previa["detalle"][1]["avisos"][0]
    r = client.post(
        "/api/v1/admin/productos/importar",
        files={"archivo": ("m.csv", csv.encode(), "text/csv")},
        data={"confirmar": "true"},
        headers=admin_h,
    ).json()
    assert r["aplicado"]
    assert client.get("/api/v1/productos/codigo/8400000000009").json()["id_categoria"] == "novedades"
    assert client.get("/api/v1/productos/P01").json()["precio"] == 35990


# --- Surtido y stock -------------------------------------------------------------------------


def test_configurar_surtido_y_precios(client, admin_h, feria):
    url = f"/api/v1/admin/sucursales/{feria}/surtido/P02"
    r = client.put(url, json={"precio_normal": 27990, "precio_evento": 24990}, headers=admin_h).json()
    assert r["precio"] == 24990 and r["stock"] == 0
    assert client.put(url, json={"precio_evento": 30000}, headers=admin_h).status_code == 422
    r = client.put(url, json={"precio_evento": None}, headers=admin_h).json()
    assert r["precio"] == 27990
    assert client.delete(url, headers=admin_h).json()["accion"] == "eliminado"


def test_ocultar_producto_con_movimientos(client, admin_h):
    sid = sid_demo(client, admin_h)
    r = client.delete(f"/api/v1/admin/sucursales/{sid}/surtido/P03", headers=admin_h).json()
    assert r["accion"] == "oculto"
    h = login_caja(client)
    assert "P03" not in {p["id_producto"] for p in client.get("/api/v1/caja/catalogo", headers=h).json()}


def test_ajustes_de_stock_con_motivo_y_documento(client, admin_h):
    sid = sid_demo(client, admin_h)
    url = f"/api/v1/admin/sucursales/{sid}/stock/ajustes"
    r = client.post(
        url,
        json={
            "tipo": "decremento",
            "motivo": "dano",
            "observacion": "Caja aplastada",
            "items": [{"id_producto": "P01", "cantidad": 2}],
        },
        headers=admin_h,
    )
    assert r.status_code == 201 and r.json()[0]["saldo"] == 18
    assert (
        client.post(
            url, json={"tipo": "decremento", "items": [{"id_producto": "P01", "cantidad": 1}]}, headers=admin_h
        ).status_code
        == 422
    )
    r = client.post(
        url,
        json={
            "tipo": "incremento",
            "documento_referencia": "GD-1234",
            "items": [{"id_producto": "P09", "cantidad": 5}],
        },
        headers=admin_h,
    )
    assert r.json()[0]["documento_referencia"] == "GD-1234"
    r = client.post(
        url,
        json={
            "tipo": "decremento",
            "motivo": "merma",
            "items": [{"id_producto": "P01", "cantidad": 1}, {"id_producto": "P04", "cantidad": 9}],
        },
        headers=admin_h,
    )
    assert r.status_code == 409 and surtido(client, admin_h, sid)["P01"]["stock"] == 18  # atómico


# --- Venta sin stock en sistema (evento) -----------------------------------------------------------


def test_venta_sin_stock_en_sistema_queda_observada(client, admin_h, feria):
    client.post(f"/api/v1/admin/sucursales/{feria}/terminales", json={"nombre": "Caja 1"}, headers=admin_h)
    client.put(f"/api/v1/admin/sucursales/{feria}/surtido/P05", json={}, headers=admin_h)  # en surtido con stock 0
    h = login_caja(client, sucursal="Colegio San José 2026")
    client.post("/api/v1/caja/turno", json={}, headers=h)
    v = nueva_venta(client, h)
    r = add(client, h, v, id_producto="P05")
    assert r.status_code == 200 and "Verifique físicamente" in r.json()["advertencias"][0]
    pagada = pagar_tarjeta(client, h, v, "T-SS").json()
    assert pagada["observacion"].startswith("Vendido sin stock") and pagada["detalles"][0]["sin_stock_sistema"]
    assert surtido(client, admin_h, feria)["P05"]["stock"] == -1
    obs = client.get("/api/v1/admin/ventas", params={"con_observacion": True}, headers=admin_h).json()
    assert [o["id_venta"] for o in obs] == [v["id_venta"]]
    r = client.post(
        f"/api/v1/admin/ventas/{v['id_venta']}/observacion/revisar",
        json={"nota": "Había 1 unidad no cargada; se corrige stock"},
        headers=admin_h,
    )
    assert r.json()["observacion_revisada"]


def test_producto_fuera_del_surtido_no_se_vende(client, admin_h, feria):
    client.post(f"/api/v1/admin/sucursales/{feria}/terminales", json={"nombre": "Caja 1"}, headers=admin_h)
    h = login_caja(client, sucursal="Colegio San José 2026")
    client.post("/api/v1/caja/turno", json={}, headers=h)
    v = nueva_venta(client, h)
    r = add(client, h, v, id_producto="P01")
    assert r.status_code == 404 and "no está habilitado" in r.json()["detail"]


# --- Anulación ----------------------------------------------------------------------------------


# Casos completos en tests/test_anulacion.py


# --- Informe del evento ------------------------------------------------------------------------------


def test_reporte_y_exportacion(client, admin_h, caja_h):
    from io import BytesIO

    from openpyxl import load_workbook

    from tests.conftest import PIN_AUT

    v = nueva_venta(client, caja_h)
    add(client, caja_h, v, id_producto="P02", cantidad=2)
    client.put(
        f"/api/v1/caja/ventas/{v['id_venta']}/items/P02/precio",
        json={"precio_unitario": 27990, "autorizacion": {"username": "admin", "pin": PIN_AUT}},
        headers=caja_h,
    )
    pagar_tarjeta(client, caja_h, v, "R-1")
    v2 = nueva_venta(client, caja_h)
    add(client, caja_h, v2, id_producto="P14")
    client.post(f"/api/v1/caja/ventas/{v2['id_venta']}/pagar", json={"medio": "efectivo"}, headers=caja_h)
    sid = sid_demo(client, admin_h)
    r = client.get(f"/api/v1/admin/sucursales/{sid}/reporte", headers=admin_h).json()
    res = r["resumen"]
    assert res["ventas_pagadas"] == 2 and res["total_vendido"] == 2 * 27990 + 6990
    assert res["descuentos_autorizados"] == 4000 and res["total_por_medio"] == {"tarjeta": 55980, "efectivo": 6990}
    p02 = next(p for p in r["productos"] if p["id_producto"] == "P02")
    assert p02["cargado"] == 20 and p02["vendido"] == 2 and p02["stock_final"] == 18 and p02["descuento"] == 4000
    x = client.get(f"/api/v1/admin/sucursales/{sid}/reporte.xlsx", headers=admin_h)
    assert x.status_code == 200 and "Informe_Tienda_Demo.xlsx" in x.headers["content-disposition"]
    wb = load_workbook(BytesIO(x.content))
    assert wb.sheetnames == [
        "Resumen",
        "Productos",
        "Reingreso bodega",
        "Ventas",
        "Detalle ventas",
        "Anulaciones",
        "Movimientos",
        "Ajustes de precio",
        "Observaciones",
    ]
    reingreso = tabla(wb["Reingreso bodega"])
    fila = next(f for f in reingreso if f["SKU"] == "JM-1002")
    assert fila["Cantidad a reingresar"] == 18 and fila["Código de barras"] == "7800000000002"
    ajustes = tabla(wb["Ajustes de precio"])
    assert ajustes[0]["Precio nuevo"] == 27990 and ajustes[0]["Autorizó"] == "Administrador Demo"
    # Formato: encabezados en negrita, montos CLP, códigos como texto, fechas reales y total con SUBTOTAL
    ws = wb["Ventas"]
    enc = fila_encabezado(ws)
    assert ws.cell(enc, 1).font.bold and ws.freeze_panes == f"A{enc + 1}" and ws.auto_filter.ref
    col = {ws.cell(enc, c).value: c for c in range(1, ws.max_column + 1)}
    assert ws.cell(enc + 1, col["Total"]).number_format == '"$"#,##0;-"$"#,##0'
    assert ws.cell(enc + 1, col["Fecha"]).is_date
    assert ws.cell(enc + 3, col["Total"]).value.startswith("=SUBTOTAL(9,")
    p = wb["Productos"]
    pe = fila_encabezado(p)
    assert p.cell(pe + 1, 2).number_format == "@" and isinstance(p.cell(pe + 1, 2).value, str)
    resumen = {f["Indicador"]: f["Valor"] for f in tabla(wb["Resumen"])}
    assert resumen["Total vendido"] == 2 * 27990 + 6990 and resumen["Ventas anuladas"] == 0


def fila_encabezado(ws) -> int:
    return next(
        r for r in range(1, 10) if ws.cell(r, 1).font.bold and ws.cell(r, 1).fill.fgColor.rgb.endswith("0F2A5C")
    )


def tabla(ws) -> list[dict]:
    """Filas de datos como diccionarios (omite título y la fila de totales)."""
    enc = fila_encabezado(ws)
    titulos = [c.value for c in ws[enc]]
    filas = []
    for valores in ws.iter_rows(min_row=enc + 1, values_only=True):
        if valores[0] in (None, "Total"):
            break
        filas.append(dict(zip(titulos, valores, strict=False)))
    return filas


def test_filtro_por_dia_usa_hora_de_chile(client, admin_h, caja_h, db_session):
    from datetime import datetime, timezone

    from app.models import Venta

    v = venta_pagada(client, caja_h)
    with db_session() as s:
        s.get(Venta, v["id_venta"]).fecha_hora = datetime(2026, 12, 9, 2, 30, tzinfo=timezone.utc)
        s.commit()
    dia8 = client.get("/api/v1/admin/ventas", params={"desde": "2026-12-08", "hasta": "2026-12-08"}, headers=admin_h)
    assert [x["id_venta"] for x in dia8.json()] == [v["id_venta"]]
