"""Carga de stock y precios por sucursal desde Excel/CSV: SKU, Nombre, Cantidad, Precio Normal, Precio Evento."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import DatoInvalido
from app.models import CargaStock, MotivoAjuste, Producto, TipoMovimiento
from app.services import planillas, sucursales
from app.services import stock as stock_svc

COLUMNAS = {
    "sku": ["sku", "codigo", "código", "cod_prod"],
    "nombre": ["nombre producto", "nombre", "descripcion", "descripción"],
    "cantidad": ["cantidad", "cant", "unidades"],
    "precio_normal": ["precio normal", "precio"],
    "precio_evento": ["precio evento", "precio oferta", "precio especial"],
}

ENCABEZADO_PLANTILLA = ["SKU", "Nombre Producto", "Cantidad", "Precio Normal", "Precio Evento"]


def plantilla() -> bytes:
    ejemplo = [
        ["JM-1001", "Aventureros del Valle", 10, 34990, 29990],
        ["JM-5002", "Set de dados poliédricos", 30, 6990, ""],
    ]
    return planillas.libro({"Carga": (ENCABEZADO_PLANTILLA, ejemplo)})


def analizar(db: Session, id_sucursal: int, contenido: bytes, archivo: str) -> list[dict]:
    sucursales.obtener(db, id_sucursal)
    filas = planillas.leer(contenido, archivo, COLUMNAS, requeridas=["sku", "cantidad"])
    vistos: set[str] = set()
    salida = []
    for f in filas:
        errores, avisos = [], []
        sku = str(f.get("sku") or "").strip().upper()
        if not sku:
            errores.append("SKU vacío")
        elif sku in vistos:
            errores.append("SKU repetido en el archivo")
        vistos.add(sku)
        cantidad = planillas.entero(f.get("cantidad"), errores, "Cantidad")
        normal = planillas.entero(f.get("precio_normal"), errores, "Precio normal", requerido=False)
        evento = planillas.entero(f.get("precio_evento"), errores, "Precio evento", requerido=False)
        p = db.scalar(select(Producto).where(func.upper(Producto.sku) == sku)) if sku else None
        if sku and not p:
            errores.append("SKU no existe en el catálogo maestro")
        nombre_archivo = str(f.get("nombre") or "").strip()
        if p and nombre_archivo and nombre_archivo.lower() != p.nombre.lower():
            avisos.append(f"Nombre distinto al del sistema: '{p.nombre}'")
        if p and not p.activo:
            avisos.append("Producto inactivo en el catálogo maestro")
        base = normal if normal is not None else (p.precio if p else None)
        if evento is not None and base is not None and evento > base:
            errores.append("Precio evento mayor que el precio normal")
        accion = None
        stock_actual = 0
        if p:
            ps = stock_svc.item(db, id_sucursal, p.id_producto)
            stock_actual = ps.stock if ps else 0
            accion = (
                "incremento" if stock_svc.tiene_movimientos(db, id_sucursal, p.id_producto) else "asignacion_inicial"
            )
            if cantidad == 0:
                accion = "solo_precio"
        salida.append(
            {
                "fila": f["_fila"],
                "sku": sku,
                "id_producto": p.id_producto if p else None,
                "nombre": p.nombre if p else nombre_archivo,
                "cantidad": cantidad,
                "precio_normal": normal,
                "precio_evento": evento,
                "stock_actual": stock_actual,
                "stock_resultante": stock_actual + (cantidad or 0),
                "accion": accion,
                "errores": errores,
                "avisos": avisos,
            }
        )
    return salida


def _resumen(filas: list[dict]) -> dict:
    return {
        "filas": len(filas),
        "unidades": sum(f["cantidad"] or 0 for f in filas if not f["errores"]),
        "con_errores": sum(bool(f["errores"]) for f in filas),
        "con_avisos": sum(bool(f["avisos"]) for f in filas),
    }


def previsualizar(db: Session, id_sucursal: int, contenido: bytes, archivo: str) -> dict:
    filas = analizar(db, id_sucursal, contenido, archivo)
    return {**_resumen(filas), "aplicado": False, "detalle": filas}


def confirmar(db: Session, id_sucursal: int, contenido: bytes, archivo: str, documento: str | None, id_usuario: int):
    filas = analizar(db, id_sucursal, contenido, archivo)
    res = _resumen(filas)
    if res["con_errores"]:
        raise DatoInvalido(f"La carga tiene {res['con_errores']} fila(s) con errores; revise la previsualización")
    documento = (documento or "").strip() or None
    try:
        carga = CargaStock(
            id_sucursal=id_sucursal,
            archivo=archivo[:200],
            documento_referencia=documento,
            filas=res["filas"],
            unidades=res["unidades"],
            id_usuario=id_usuario,
        )
        db.add(carga)
        db.flush()
        for f in filas:
            ps = stock_svc.item(db, id_sucursal, f["id_producto"], crear=True)
            ps.visible = True
            if f["precio_normal"] is not None:
                ps.precio_normal = f["precio_normal"]
            ps.precio_evento = f["precio_evento"]
            if f["cantidad"]:
                stock_svc.aplicar(
                    db,
                    id_sucursal,
                    f["id_producto"],
                    TipoMovimiento(f["accion"]),
                    f["cantidad"],
                    id_usuario,
                    motivo=MotivoAjuste.carga_excel,
                    documento=documento or archivo[:100],
                    id_carga=carga.id_carga,
                )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {**res, "aplicado": True, "id_carga": carga.id_carga, "detalle": filas}
