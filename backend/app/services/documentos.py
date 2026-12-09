"""Boleta electrónica (Blueline) y registro en Softland, con cola y reintentos.

- El folio se guarda apenas se obtiene: si falla la generación del TED se reintenta con el mismo folio.
- `en_proceso` se toma con un UPDATE condicional para que dos solicitudes no emitan dos veces.
- Las llamadas HTTP se hacen fuera de transacciones abiertas.
"""

import json
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.errors import ConflictoRegla, NoEncontrado
from app.integraciones import blueline, montos, softland
from app.integraciones.blueline import ErrorIntegracion, LineaDTE
from app.models import (
    DocumentoTributario,
    EstadoEmision,
    EstadoSync,
    EstadoVenta,
    SincronizacionERP,
    Sucursal,
)
from app.services import ventas
from app.tiempo import a_local

log = logging.getLogger("pos.integraciones")
REINTENTABLES = (EstadoEmision.pendiente, EstadoEmision.folio_asignado, EstadoEmision.error)


def cliente_http() -> httpx.Client:
    """Punto único para crear el cliente HTTP (las pruebas lo reemplazan por uno simulado)."""
    return httpx.Client()


def _ahora():
    return datetime.now(timezone.utc)


def calcular(venta) -> tuple[int, int, list[LineaDTE]]:
    neto, iva = montos.neto_iva(venta.total)
    netos = montos.netos_por_linea([d.subtotal for d in venta.detalles], neto)
    lineas = [
        LineaDTE(
            sku=d.producto.sku,
            nombre=d.producto.nombre,
            cantidad=d.cantidad,
            neto_linea=n,
            precio_unitario_neto=montos.precio_unitario_neto(n, d.cantidad),
        )
        for d, n in zip(venta.detalles, netos, strict=True)
    ]
    return neto, iva, lineas


def _tomar(db: Session, modelo, pk_col, pk, estados) -> bool:
    res = db.execute(
        update(modelo)
        .where(pk_col == pk, modelo.en_proceso.is_(False), modelo.estado.in_(estados))
        .values(en_proceso=True)
    )
    db.commit()
    return res.rowcount == 1


# --- Boleta -------------------------------------------------------------------------


def solicitar_boleta(db: Session, venta, email: str | None = None) -> DocumentoTributario:
    if venta.estado != EstadoVenta.pagada:
        raise ConflictoRegla("Solo se emiten boletas de ventas pagadas")
    doc = venta.documento
    if not doc:
        raise NoEncontrado("La venta no tiene documento asociado")
    if email:
        venta.email_cliente = email
    if doc.estado == EstadoEmision.no_solicitado:
        doc.estado = EstadoEmision.pendiente
        doc.solicitado = _ahora()
    db.commit()
    if doc.estado in REINTENTABLES:
        procesar_documento(db, doc.id_documento)
    db.refresh(doc)
    return doc


def procesar_documento(db: Session, id_documento: int) -> None:
    if not _tomar(db, DocumentoTributario, DocumentoTributario.id_documento, id_documento, REINTENTABLES):
        return
    doc = db.get(DocumentoTributario, id_documento)
    db.refresh(doc)
    venta = ventas.obtener(db, doc.id_venta)
    try:
        neto, iva, lineas = calcular(venta)
        fecha = a_local(venta.fecha_hora).date()
        correo = venta.email_cliente or settings.dte_correo_receptor_defecto
        doc.neto, doc.iva, doc.fecha_emision, doc.tipo = neto, iva, fecha, settings.dte_tipo
        if blueline.simulado():
            doc.simulado = True
            doc.folio = doc.folio or 900000 + doc.id_documento
            doc.url_pdf = None
            doc.ted = f'<TED version="1.0"><DD><F>{doc.folio}</F><MNT>{venta.total}</MNT></DD></TED>'
        else:
            with cliente_http() as client:
                if doc.folio is None:
                    doc.folio = blueline.pedir_folio(client)
                    doc.estado = EstadoEmision.folio_asignado
                    db.commit()  # el folio queda guardado aunque falle el paso siguiente
                cuerpo = blueline.cuerpo_ted(doc.folio, fecha, lineas, neto, iva, venta.total, correo)
                r = blueline.generar_ted(client, cuerpo)
            doc.url_pdf, doc.ted = r["url_pdf"], r["ted"]
        doc.estado = EstadoEmision.emitido
        doc.emitido = _ahora()
        doc.ultimo_error = None
        if not db.scalar(select(SincronizacionERP).where(SincronizacionERP.id_venta == venta.id_venta)):
            db.add(SincronizacionERP(id_venta=venta.id_venta))
        db.commit()
    except ErrorIntegracion as exc:
        db.rollback()
        doc = db.get(DocumentoTributario, id_documento)
        doc.estado = EstadoEmision.folio_asignado if doc.folio else EstadoEmision.error
        doc.ultimo_error = str(exc)
        log.warning("Boleta venta %s: %s", doc.id_venta, exc)
    finally:
        doc = db.get(DocumentoTributario, id_documento)
        doc.intentos += 1
        doc.en_proceso = False
        db.commit()
    if doc.estado == EstadoEmision.emitido:
        sync = db.scalar(select(SincronizacionERP).where(SincronizacionERP.id_venta == doc.id_venta))
        procesar_erp(db, sync.id_sincronizacion)


# --- Softland -------------------------------------------------------------------------


def payload_softland(db: Session, venta, doc: DocumentoTributario) -> dict:
    s = db.get(Sucursal, venta.id_sucursal)
    neto, iva, lineas = calcular(venta)
    fecha = a_local(venta.fecha_hora).date()
    return {
        "folio": doc.folio,
        "fecha": f"{fecha.isoformat()}T00:00:00",
        "oc_numero": settings.erp_oc_numero,
        "email_cliente": venta.email_cliente or settings.dte_correo_receptor_defecto,
        "cod_bodega": s.erp_cod_bodega or settings.erp_cod_bodega,
        "productos": [
            {
                "cod_prod": ln.sku,
                "descripcion": ln.nombre,
                "cantidad": ln.cantidad,
                "precio_unitario": montos.redondear(montos.Decimal(ln.neto_linea) / ln.cantidad),
            }
            for ln in lineas
        ],
        "usuario": settings.erp_usuario,
        "cod_vendedor": s.erp_cod_vendedor or settings.erp_cod_vendedor,
        "cod_aux": s.erp_cod_aux or settings.erp_cod_aux,
        "neto_afecto": neto,
        "iva": iva,
        "total": venta.total,
        "sub_total": neto,
    }


def procesar_erp(db: Session, id_sync: int) -> None:
    if not _tomar(
        db, SincronizacionERP, SincronizacionERP.id_sincronizacion, id_sync, (EstadoSync.pendiente, EstadoSync.error)
    ):
        return
    sync = db.get(SincronizacionERP, id_sync)
    db.refresh(sync)
    venta = ventas.obtener(db, sync.id_venta)
    try:
        payload = payload_softland(db, venta, venta.documento)
        sync.payload = json.dumps(payload, ensure_ascii=False)
        if softland.simulado():
            sync.simulado = True
            sync.respuesta = "SIMULADO: sin URL de Softland configurada"
        else:
            with cliente_http() as client:
                sync.respuesta = softland.enviar(client, payload)
        sync.estado = EstadoSync.enviado
        sync.enviado = _ahora()
        sync.ultimo_error = None
    except ErrorIntegracion as exc:
        sync.estado = EstadoSync.error
        sync.ultimo_error = str(exc)
        log.warning("Softland venta %s: %s", sync.id_venta, exc)
    finally:
        sync.intentos += 1
        sync.en_proceso = False
        db.commit()


# --- Cola -------------------------------------------------------------------------------


def procesar_cola(db: Session) -> dict:
    docs = db.scalars(
        select(DocumentoTributario.id_documento).where(
            DocumentoTributario.estado.in_(REINTENTABLES), DocumentoTributario.intentos < settings.cola_max_intentos
        )
    ).all()
    for i in docs:
        procesar_documento(db, i)
    syncs = db.scalars(
        select(SincronizacionERP.id_sincronizacion).where(
            SincronizacionERP.estado.in_((EstadoSync.pendiente, EstadoSync.error)),
            SincronizacionERP.intentos < settings.cola_max_intentos,
        )
    ).all()
    for i in syncs:
        procesar_erp(db, i)
    return {"boletas_procesadas": len(docs), "envios_erp_procesados": len(syncs)}


def pendientes(db: Session) -> dict:
    docs = db.scalars(select(DocumentoTributario).where(DocumentoTributario.estado.in_(REINTENTABLES))).all()
    syncs = db.scalars(
        select(SincronizacionERP).where(SincronizacionERP.estado.in_((EstadoSync.pendiente, EstadoSync.error)))
    ).all()
    return {
        "boletas": [
            {
                "id_venta": d.id_venta,
                "numero": ventas.numero_venta(d.id_venta),
                "estado": d.estado,
                "folio": d.folio,
                "intentos": d.intentos,
                "ultimo_error": d.ultimo_error,
            }
            for d in docs
        ],
        "erp": [
            {
                "id_venta": s.id_venta,
                "numero": ventas.numero_venta(s.id_venta),
                "estado": s.estado,
                "intentos": s.intentos,
                "ultimo_error": s.ultimo_error,
            }
            for s in syncs
        ],
    }


def reintentar_venta(db: Session, id_venta: int) -> dict:
    venta = ventas.obtener(db, id_venta)
    doc = venta.documento
    if not doc:
        raise NoEncontrado("La venta no tiene documento")
    if doc.estado == EstadoEmision.no_solicitado:
        return {"documento": ventas.documento_a_dict(solicitar_boleta(db, venta))}
    db.execute(
        update(DocumentoTributario).where(DocumentoTributario.id_documento == doc.id_documento).values(intentos=0)
    )
    db.commit()
    procesar_documento(db, doc.id_documento)
    sync = db.scalar(select(SincronizacionERP).where(SincronizacionERP.id_venta == id_venta))
    if sync and sync.estado != EstadoSync.enviado:
        procesar_erp(db, sync.id_sincronizacion)
    venta = ventas.obtener(db, id_venta)
    sync = db.scalar(select(SincronizacionERP).where(SincronizacionERP.id_venta == id_venta))
    return {
        "documento": ventas.documento_a_dict(venta.documento),
        "erp": None
        if not sync
        else {"estado": sync.estado, "intentos": sync.intentos, "ultimo_error": sync.ultimo_error},
    }
