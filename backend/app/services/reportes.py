"""Informe de la sucursal/evento: ventas, stock final, movimientos, descuentos, observaciones e integraciones."""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AjustePrecio,
    DocumentoTributario,
    EstadoVenta,
    MovimientoStock,
    ProductoSucursal,
    SincronizacionERP,
    TipoMovimiento,
    Venta,
)
from app.services import planillas, sucursales, ventas
from app.services.stock import listar_movimientos
from app.tiempo import a_local

ETIQUETA_MOV = {
    "asignacion_inicial": "Asignación inicial",
    "incremento": "Incremento",
    "decremento": "Decremento",
    "venta": "Venta",
    "anulacion_venta": "Anulación de venta",
}


def _fecha(dt) -> str:
    return a_local(dt).strftime("%Y-%m-%d %H:%M") if dt else ""


def reporte(db: Session, id_sucursal: int) -> dict:
    s = sucursales.obtener(db, id_sucursal)
    todas = ventas.listar(db, id_sucursal=id_sucursal, limite=100_000)
    pagadas = [v for v in todas if v.estado == EstadoVenta.pagada]
    por_estado = defaultdict(int)
    for v in todas:
        por_estado[v.estado.value] += 1
    por_medio, por_cajero, por_terminal = defaultdict(int), defaultdict(int), defaultdict(int)
    for v in pagadas:
        por_medio[v.medio_pago.value] += v.total
        por_cajero[v.usuario.nombre if v.usuario else "—"] += v.total
        por_terminal[v.terminal.nombre] += v.total

    movs = db.scalars(select(MovimientoStock).where(MovimientoStock.id_sucursal == id_sucursal)).all()
    acum = defaultdict(lambda: defaultdict(int))
    for m in movs:
        acum[m.id_producto][m.tipo.value] += m.cantidad
    vendido_monto, vendido_lista = defaultdict(int), defaultdict(int)
    for v in pagadas:
        for d in v.detalles:
            vendido_monto[d.id_producto] += d.subtotal
            vendido_lista[d.id_producto] += d.cantidad * d.precio_lista

    productos = []
    for ps in db.scalars(
        select(ProductoSucursal)
        .options(selectinload(ProductoSucursal.producto))
        .where(ProductoSucursal.id_sucursal == id_sucursal)
    ):
        a = acum[ps.id_producto]
        cargado = a[TipoMovimiento.asignacion_inicial.value] + a[TipoMovimiento.incremento.value]
        productos.append(
            {
                "id_producto": ps.id_producto,
                "sku": ps.producto.sku,
                "codigo_barras": ps.producto.codigo_barras,
                "nombre": ps.producto.nombre,
                "precio_normal": ps.precio_lista,
                "precio_evento": ps.precio_evento,
                "cargado": cargado,
                "decrementos": -a[TipoMovimiento.decremento.value],
                "vendido": -a[TipoMovimiento.venta.value] - a[TipoMovimiento.anulacion_venta.value],
                "stock_final": ps.stock,
                "monto_vendido": vendido_monto[ps.id_producto],
                "descuento": vendido_lista[ps.id_producto] - vendido_monto[ps.id_producto],
                "visible": ps.visible,
            }
        )
    productos.sort(key=lambda p: p["nombre"])

    docs = db.scalars(select(DocumentoTributario).join(Venta).where(Venta.id_sucursal == id_sucursal)).all()
    syncs = db.scalars(select(SincronizacionERP).join(Venta).where(Venta.id_sucursal == id_sucursal)).all()
    boletas, erp = defaultdict(int), defaultdict(int)
    for d in docs:
        boletas[d.estado.value] += 1
    for x in syncs:
        erp[x.estado.value] += 1
    observadas = [v for v in todas if v.observacion]
    total = sum(v.total for v in pagadas)
    total_lista = sum(v.total_lista for v in pagadas)
    return {
        "sucursal": {
            "id_sucursal": s.id_sucursal,
            "nombre": s.nombre,
            "tipo": s.tipo,
            "estado": s.estado,
            "fecha_inicio": s.fecha_inicio,
            "fecha_fin": s.fecha_fin,
        },
        "resumen": {
            "ventas_pagadas": len(pagadas),
            "ventas_por_estado": dict(por_estado),
            "total_vendido": total,
            "total_a_precio_vigente": total_lista,
            "descuentos_autorizados": total_lista - total,
            "ticket_promedio": round(total / len(pagadas)) if pagadas else 0,
            "unidades_vendidas": sum(d.cantidad for v in pagadas for d in v.detalles),
            "total_por_medio": dict(por_medio),
            "total_por_cajero": dict(por_cajero),
            "total_por_terminal": dict(por_terminal),
            "ventas_con_observacion": len(observadas),
            "observaciones_pendientes": sum(not v.observacion_revisada for v in observadas),
            "boletas_por_estado": dict(boletas),
            "envios_erp_por_estado": dict(erp),
            "stock_final_unidades": sum(p["stock_final"] for p in productos),
        },
        "productos": productos,
        "observaciones": [
            {
                "id_venta": v.id_venta,
                "numero": ventas.numero_venta(v.id_venta),
                "fecha_hora": v.fecha_hora,
                "observacion": v.observacion,
                "revisada": v.observacion_revisada,
                "nota_revision": v.nota_revision,
            }
            for v in observadas
        ],
    }


def exportar_xlsx(db: Session, id_sucursal: int) -> tuple[bytes, str]:
    r = reporte(db, id_sucursal)
    res = r["resumen"]
    suc = r["sucursal"]
    resumen = [
        ["Sucursal", suc["nombre"]],
        ["Tipo", suc["tipo"].value],
        ["Estado", suc["estado"].value],
        ["Desde", str(suc["fecha_inicio"] or "")],
        ["Hasta", str(suc["fecha_fin"] or "")],
        ["Ventas pagadas", res["ventas_pagadas"]],
        ["Total vendido", res["total_vendido"]],
        ["Total a precio vigente", res["total_a_precio_vigente"]],
        ["Descuentos autorizados", res["descuentos_autorizados"]],
        ["Ticket promedio", res["ticket_promedio"]],
        ["Unidades vendidas", res["unidades_vendidas"]],
        ["Stock final (unidades)", res["stock_final_unidades"]],
        ["Ventas con observación", res["ventas_con_observacion"]],
        ["Observaciones pendientes", res["observaciones_pendientes"]],
    ]
    resumen += [[f"Total {k}", v] for k, v in res["total_por_medio"].items()]
    resumen += [[f"Cajero: {k}", v] for k, v in res["total_por_cajero"].items()]
    resumen += [[f"Caja: {k}", v] for k, v in res["total_por_terminal"].items()]
    resumen += [[f"Boletas {k}", v] for k, v in res["boletas_por_estado"].items()]
    resumen += [[f"Envíos ERP {k}", v] for k, v in res["envios_erp_por_estado"].items()]

    prod = [
        [
            p["sku"],
            p["codigo_barras"] or "",
            p["nombre"],
            p["precio_normal"],
            p["precio_evento"] or "",
            p["cargado"],
            p["decrementos"],
            p["vendido"],
            p["stock_final"],
            p["monto_vendido"],
            p["descuento"],
        ]
        for p in r["productos"]
    ]
    reingreso = [[p["sku"], p["nombre"], p["stock_final"]] for p in r["productos"] if p["stock_final"] > 0]

    vts = ventas.listar(db, id_sucursal=id_sucursal, limite=100_000)
    filas_v, filas_d = [], []
    for v in sorted(vts, key=lambda x: x.id_venta):
        pago = v.pagos[-1] if v.pagos else None
        doc = v.documento
        filas_v.append(
            [
                ventas.numero_venta(v.id_venta),
                _fecha(v.fecha_hora),
                v.terminal.nombre,
                v.usuario.nombre if v.usuario else "",
                v.estado.value,
                v.medio_pago.value if v.medio_pago else "",
                pago.codigo_transaccion if pago else "",
                v.total_lista,
                v.total,
                v.total_lista - v.total,
                doc.folio if doc else "",
                doc.estado.value if doc else "",
                v.observacion or "",
                v.motivo_anulacion or "",
            ]
        )
        for d in v.detalles:
            filas_d.append(
                [
                    ventas.numero_venta(v.id_venta),
                    v.estado.value,
                    d.producto.sku,
                    d.producto.nombre,
                    d.cantidad,
                    d.precio_lista,
                    d.precio_unitario,
                    d.subtotal,
                    "sí" if d.sin_stock_sistema else "",
                ]
            )

    movs = [
        [
            _fecha(m.fecha),
            m.producto.sku,
            m.producto.nombre,
            ETIQUETA_MOV[m.tipo.value],
            m.cantidad,
            m.saldo,
            m.motivo.value if m.motivo else "",
            m.observacion or "",
            m.documento_referencia or "",
            ventas.numero_venta(m.id_venta) if m.id_venta else "",
            m.usuario.nombre if m.usuario else "",
        ]
        for m in reversed(listar_movimientos(db, id_sucursal, limite=1_000_000))
    ]
    ajustes = [
        [
            _fecha(a.fecha),
            ventas.numero_venta(a.id_venta),
            a.producto.sku,
            a.producto.nombre,
            a.precio_lista,
            a.precio_anterior,
            a.precio_nuevo,
            a.motivo or "",
            a.cajero.nombre if a.cajero else "",
            a.autorizador.nombre if a.autorizador else "",
        ]
        for a in db.scalars(
            select(AjustePrecio).join(Venta).where(Venta.id_sucursal == id_sucursal).order_by(AjustePrecio.id_ajuste)
        )
    ]
    obs = [
        [
            o["numero"],
            _fecha(o["fecha_hora"]),
            o["observacion"],
            "sí" if o["revisada"] else "no",
            o["nota_revision"] or "",
        ]
        for o in r["observaciones"]
    ]

    contenido = planillas.libro(
        {
            "Resumen": (["Indicador", "Valor"], resumen),
            "Productos": (
                [
                    "SKU",
                    "Código de barras",
                    "Nombre",
                    "Precio normal",
                    "Precio evento",
                    "Cargado",
                    "Decrementos",
                    "Vendido",
                    "Stock final",
                    "Monto vendido",
                    "Descuento",
                ],
                prod,
            ),
            "Reingreso bodega": (["SKU", "Nombre", "Cantidad a reingresar"], reingreso),
            "Ventas": (
                [
                    "N°",
                    "Fecha",
                    "Caja",
                    "Cajero",
                    "Estado",
                    "Medio",
                    "Cód. transacción",
                    "Total vigente",
                    "Total",
                    "Descuento",
                    "Folio",
                    "Boleta",
                    "Observación",
                    "Motivo anulación",
                ],
                filas_v,
            ),
            "Detalle ventas": (
                [
                    "N°",
                    "Estado",
                    "SKU",
                    "Producto",
                    "Cantidad",
                    "Precio vigente",
                    "Precio cobrado",
                    "Subtotal",
                    "Sin stock en sistema",
                ],
                filas_d,
            ),
            "Movimientos": (
                [
                    "Fecha",
                    "SKU",
                    "Producto",
                    "Tipo",
                    "Cantidad",
                    "Saldo",
                    "Motivo",
                    "Observación",
                    "Documento",
                    "Venta",
                    "Usuario",
                ],
                movs,
            ),
            "Ajustes de precio": (
                [
                    "Fecha",
                    "Venta",
                    "SKU",
                    "Producto",
                    "Precio vigente",
                    "Precio anterior",
                    "Precio nuevo",
                    "Motivo",
                    "Cajero",
                    "Autorizó",
                ],
                ajustes,
            ),
            "Observaciones": (["Venta", "Fecha", "Observación", "Revisada", "Nota"], obs),
        }
    )
    nombre = "".join(c if c.isalnum() or c in " -_" else "_" for c in suc["nombre"]).strip().replace(" ", "_")
    return contenido, f"Informe_{nombre}.xlsx"
