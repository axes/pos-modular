"""Informe de la sucursal/evento: ventas, stock final, movimientos, descuentos, observaciones e integraciones."""

from collections import defaultdict
from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AjustePrecio,
    DocumentoTributario,
    EnvioEmail,
    EstadoVenta,
    MovimientoStock,
    ProductoSucursal,
    SincronizacionERP,
    TipoMovimiento,
    Venta,
)
from app.services import planillas, sucursales, ventas
from app.services.documentos import estado_integraciones
from app.services.planillas import Columna, Hoja
from app.services.stock import listar_movimientos
from app.tiempo import a_local

ETIQUETA_MOTIVO = {
    "merma": "Merma",
    "dano": "Daño",
    "perdida": "Pérdida",
    "devolucion_bodega": "Devolución a bodega",
    "correccion_conteo": "Corrección de conteo",
    "reposicion": "Reposición",
    "carga_excel": "Carga Excel",
    "otro": "Otro",
}
ETIQUETA_MOV = {
    "asignacion_inicial": "Asignación inicial",
    "incremento": "Incremento",
    "decremento": "Decremento",
    "venta": "Venta",
    "anulacion_venta": "Anulación de venta",
}


def _fecha(dt):
    """Fecha y hora local como valor de fecha de Excel (sin zona)."""
    return a_local(dt).replace(tzinfo=None) if dt else None


ESTADO_PASO = {"ok": "correcto", "no_aplica": "", "no_solicitado": "sin generar", "en_proceso": "enviando"}


def _paso(p: dict) -> str:
    return ESTADO_PASO.get(p["estado"], p["estado"]) + (" (simulado)" if p["simulado"] and p["estado"] == "ok" else "")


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
    envios = db.scalars(select(EnvioEmail).join(Venta).where(Venta.id_sucursal == id_sucursal)).all()
    boletas, erp, emails = defaultdict(int), defaultdict(int), defaultdict(int)
    for e in envios:
        emails[e.estado.value] += 1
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
            "emails_por_estado": dict(emails),
            "ventas_anuladas": por_estado.get(EstadoVenta.anulada.value, 0),
            "total_anulado": sum(v.total for v in todas if v.estado == EstadoVenta.anulada),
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
    from datetime import datetime

    r = reporte(db, id_sucursal)
    res = r["resumen"]
    suc = r["sucursal"]
    rango = " al ".join(f"{d:%d-%m-%Y}" for d in (suc["fecha_inicio"], suc["fecha_fin"]) if d)
    generado = f"Generado el {a_local(datetime.now(timezone.utc)):%d-%m-%Y %H:%M} · POS Modular"
    titulo = f"Informe del evento · {suc['nombre']}"

    # Resumen: [indicador, valor, formato]
    resumen = [
        ["Sucursal", suc["nombre"], "general"],
        ["Tipo", suc["tipo"].value, "general"],
        ["Estado", suc["estado"].value, "general"],
        ["Fechas", rango or "—", "general"],
        ["Ventas pagadas", res["ventas_pagadas"], "entero"],
        ["Total vendido", res["total_vendido"], "clp"],
        ["Total a precio vigente", res["total_a_precio_vigente"], "clp"],
        ["Descuentos autorizados", res["descuentos_autorizados"], "clp"],
        ["Ticket promedio", res["ticket_promedio"], "clp"],
        ["Unidades vendidas", res["unidades_vendidas"], "entero"],
        ["Stock final (unidades)", res["stock_final_unidades"], "entero"],
        ["Ventas anuladas", res["ventas_anuladas"], "entero"],
        ["Total anulado", res["total_anulado"], "clp"],
        ["Ventas con observación", res["ventas_con_observacion"], "entero"],
        ["Observaciones pendientes", res["observaciones_pendientes"], "entero"],
    ]
    resumen += [[f"Total {k}", v, "clp"] for k, v in sorted(res["total_por_medio"].items())]
    resumen += [[f"Cajero: {k}", v, "clp"] for k, v in sorted(res["total_por_cajero"].items())]
    resumen += [[f"Caja: {k}", v, "clp"] for k, v in sorted(res["total_por_terminal"].items())]
    resumen += [[f"Boletas: {k}", v, "entero"] for k, v in sorted(res["boletas_por_estado"].items())]
    resumen += [[f"Envíos a Softland: {k}", v, "entero"] for k, v in sorted(res["envios_erp_por_estado"].items())]
    resumen += [[f"Emails: {k}", v, "entero"] for k, v in sorted(res["emails_por_estado"].items())]

    prod = [
        [
            p["sku"],
            p["codigo_barras"],
            p["nombre"],
            p["precio_normal"],
            p["precio_evento"],
            p["cargado"],
            p["decrementos"],
            p["vendido"],
            p["stock_final"],
            p["monto_vendido"],
            p["descuento"],
        ]
        for p in r["productos"]
    ]
    reingreso = [
        [p["sku"], p["codigo_barras"], p["nombre"], p["stock_final"]] for p in r["productos"] if p["stock_final"] > 0
    ]

    vts = ventas.listar(db, id_sucursal=id_sucursal, limite=100_000)
    filas_v, filas_d, filas_a = [], [], []
    for v in sorted(vts, key=lambda x: x.id_venta):
        pago = v.pagos[-1] if v.pagos else None
        doc = v.documento
        integ = estado_integraciones(v)
        filas_v.append(
            [
                ventas.numero_venta(v.id_venta),
                _fecha(v.fecha_hora),
                v.terminal.nombre,
                v.usuario.nombre if v.usuario else None,
                v.estado.value,
                v.medio_pago.value if v.medio_pago else None,
                pago.codigo_transaccion if pago else None,
                v.total_lista,
                v.total,
                v.total_lista - v.total,
                doc.folio if doc else None,
                doc.estado.value.replace("_", " ") if doc else None,
                _paso(integ["softland"]),
                _paso(integ["email"]),
                v.email_cliente,
                v.observacion,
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
                    "sí" if d.sin_stock_sistema else None,
                ]
            )
        if v.estado == EstadoVenta.anulada:
            filas_a.append(
                [
                    ventas.numero_venta(v.id_venta),
                    _fecha(v.fecha_anulacion),
                    v.total,
                    doc.folio if doc and doc.estado.value == "emitido" else None,
                    v.folio_nota_credito,
                    {True: "devuelto", False: "pérdida"}.get(v.stock_devuelto, "devuelto"),
                    v.motivo_anulacion,
                    v.anulada_por.nombre if v.anulada_por else None,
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
            ETIQUETA_MOTIVO.get(m.motivo.value, m.motivo.value) if m.motivo else None,
            m.observacion,
            m.documento_referencia,
            ventas.numero_venta(m.id_venta) if m.id_venta else None,
            m.usuario.nombre if m.usuario else None,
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
            a.motivo,
            a.cajero.nombre if a.cajero else None,
            a.autorizador.nombre if a.autorizador else None,
        ]
        for a in db.scalars(
            select(AjustePrecio).join(Venta).where(Venta.id_sucursal == id_sucursal).order_by(AjustePrecio.id_ajuste)
        )
    ]
    obs = [
        [o["numero"], _fecha(o["fecha_hora"]), o["observacion"], "sí" if o["revisada"] else "no", o["nota_revision"]]
        for o in r["observaciones"]
    ]

    C = Columna
    contenido = planillas.libro(
        {
            "Resumen": Hoja(
                [C("Indicador", ancho=34), C("Valor", ancho=22)], resumen, titulo, generado, formato_por_fila=2
            ),
            "Productos": Hoja(
                [
                    C("SKU", "texto"),
                    C("Código de barras", "texto"),
                    C("Nombre"),
                    C("Precio normal", "clp"),
                    C("Precio evento", "clp"),
                    C("Cargado", "entero", True),
                    C("Decrementos", "entero", True),
                    C("Vendido", "entero", True),
                    C("Stock final", "entero", True),
                    C("Monto vendido", "clp", True),
                    C("Descuento", "clp", True),
                ],
                prod,
                titulo,
                "Cargado = asignación inicial + incrementos. Decrementos incluye mermas, daños y pérdidas.",
            ),
            "Reingreso bodega": Hoja(
                [
                    C("SKU", "texto"),
                    C("Código de barras", "texto"),
                    C("Nombre"),
                    C("Cantidad a reingresar", "entero", True),
                ],
                reingreso,
                f"Reingreso a bodega · {suc['nombre']}",
                "Stock final por producto, para la guía de reingreso.",
            ),
            "Ventas": Hoja(
                [
                    C("N°", "texto"),
                    C("Fecha", "fecha"),
                    C("Caja"),
                    C("Cajero"),
                    C("Estado"),
                    C("Medio"),
                    C("Cód. transacción", "texto"),
                    C("Total vigente", "clp", True),
                    C("Total", "clp", True),
                    C("Descuento", "clp", True),
                    C("Folio boleta", "folio"),
                    C("Boleta"),
                    C("Softland"),
                    C("Email"),
                    C("Email cliente"),
                    C("Observación"),
                ],
                filas_v,
                titulo,
                "Incluye ventas anuladas (ver hoja Anulaciones); los totales suman todas las filas visibles.",
            ),
            "Detalle ventas": Hoja(
                [
                    C("N°", "texto"),
                    C("Estado"),
                    C("SKU", "texto"),
                    C("Producto"),
                    C("Cantidad", "entero", True),
                    C("Precio vigente", "clp"),
                    C("Precio cobrado", "clp"),
                    C("Subtotal", "clp", True),
                    C("Sin stock en sistema"),
                ],
                filas_d,
            ),
            "Anulaciones": Hoja(
                [
                    C("Venta", "texto"),
                    C("Fecha anulación", "fecha"),
                    C("Total", "clp", True),
                    C("Folio boleta", "folio"),
                    C("Folio nota de crédito", "folio"),
                    C("Stock"),
                    C("Motivo"),
                    C("Autorizó"),
                ],
                filas_a,
                f"Ventas anuladas · {suc['nombre']}",
                "Stock «pérdida»: los productos no volvieron al stock y figuran como decremento por pérdida.",
            ),
            "Movimientos": Hoja(
                [
                    C("Fecha", "fecha"),
                    C("SKU", "texto"),
                    C("Producto"),
                    C("Tipo"),
                    C("Cantidad", "entero"),
                    C("Saldo", "entero"),
                    C("Motivo"),
                    C("Observación"),
                    C("Documento"),
                    C("Venta", "texto"),
                    C("Usuario"),
                ],
                movs,
            ),
            "Ajustes de precio": Hoja(
                [
                    C("Fecha", "fecha"),
                    C("Venta", "texto"),
                    C("SKU", "texto"),
                    C("Producto"),
                    C("Precio vigente", "clp"),
                    C("Precio anterior", "clp"),
                    C("Precio nuevo", "clp"),
                    C("Motivo"),
                    C("Cajero"),
                    C("Autorizó"),
                ],
                ajustes,
            ),
            "Observaciones": Hoja(
                [C("Venta", "texto"), C("Fecha", "fecha"), C("Observación"), C("Revisada"), C("Nota")], obs
            ),
        }
    )
    nombre = "".join(c if c.isalnum() or c in " -_" else "_" for c in suc["nombre"]).strip().replace(" ", "_")
    return contenido, f"Informe_{nombre}.xlsx"
