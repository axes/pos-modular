"""Flujo posterior al pago, con cola y reintentos: boleta (Blueline) → Softland → email al cliente.

Cada paso tiene su propio estado y puede reintentarse solo o como flujo completo. Todo es idempotente:
un paso ya completado no se repite al reintentar.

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
from app.integraciones import blueline, correo, montos, softland
from app.integraciones.blueline import ErrorIntegracion, LineaDTE
from app.models import (
    DocumentoTributario,
    EnvioEmail,
    EstadoEmision,
    EstadoSync,
    EstadoVenta,
    SincronizacionERP,
    Sucursal,
)
from app.services import boleta_pdf, ventas
from app.tiempo import a_local

log = logging.getLogger("pos.integraciones")
REINTENTABLES = (EstadoEmision.pendiente, EstadoEmision.folio_asignado, EstadoEmision.error)
SYNC_PENDIENTES = (EstadoSync.pendiente, EstadoSync.error)
PASOS = ("boleta", "softland", "email")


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
        venta.email_cliente = email.strip()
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
    if venta.estado != EstadoVenta.pagada:
        doc.en_proceso = False
        db.commit()
        return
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
        _crear_pasos_siguientes(db, venta)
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
        _procesar_siguientes(db, doc.id_venta)


def _crear_pasos_siguientes(db: Session, venta) -> None:
    """Con la boleta emitida se crean los pasos que dependen de ella (si no existen)."""
    if not db.scalar(select(SincronizacionERP).where(SincronizacionERP.id_venta == venta.id_venta)):
        db.add(SincronizacionERP(id_venta=venta.id_venta))
    if venta.email_cliente and not db.scalar(select(EnvioEmail).where(EnvioEmail.id_venta == venta.id_venta)):
        db.add(EnvioEmail(id_venta=venta.id_venta, destinatario=venta.email_cliente))


def _procesar_siguientes(db: Session, id_venta: int) -> None:
    sync = db.scalar(select(SincronizacionERP).where(SincronizacionERP.id_venta == id_venta))
    if sync and sync.estado in SYNC_PENDIENTES:
        procesar_erp(db, sync.id_sincronizacion)
    envio = db.scalar(select(EnvioEmail).where(EnvioEmail.id_venta == id_venta))
    if envio and envio.estado in SYNC_PENDIENTES:
        procesar_email(db, envio.id_envio)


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
    if venta.estado != EstadoVenta.pagada:  # anulada mientras estaba en cola
        sync.en_proceso = False
        db.commit()
        return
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


# --- Email ----------------------------------------------------------------------------


def procesar_email(db: Session, id_envio: int) -> None:
    if not _tomar(db, EnvioEmail, EnvioEmail.id_envio, id_envio, SYNC_PENDIENTES):
        return
    envio = db.get(EnvioEmail, id_envio)
    db.refresh(envio)
    venta = ventas.obtener(db, envio.id_venta)
    if venta.estado != EstadoVenta.pagada:
        envio.en_proceso = False
        db.commit()
        return
    try:
        doc = venta.documento
        pdf = boleta_pdf.generar(venta, doc)
        if correo.simulado():
            envio.simulado = True
            envio.id_mensaje = "SIMULADO: sin servidor SMTP configurado"
        else:
            asunto = f"Boleta electrónica N° {doc.folio} · {settings.dte_razon_social}"
            texto = (
                f"Gracias por su compra.\n\nAdjuntamos la boleta electrónica N° {doc.folio} por un total de "
                f"{boleta_pdf.pesos(venta.total)}.\n\n{settings.dte_razon_social} · RUT {settings.dte_rut_emisor}\n"
            )
            envio.id_mensaje = correo.enviar(envio.destinatario, asunto, texto, pdf, f"boleta-{doc.folio}.pdf")
        envio.estado = EstadoSync.enviado
        envio.enviado = _ahora()
        envio.ultimo_error = None
    except ErrorIntegracion as exc:
        envio.estado = EstadoSync.error
        envio.ultimo_error = str(exc)
        log.warning("Email venta %s: %s", envio.id_venta, exc)
    except Exception as exc:  # noqa: BLE001  un error inesperado no debe interrumpir la caja: queda para reintento
        envio.estado = EstadoSync.error
        envio.ultimo_error = f"Error interno al preparar el email: {exc.__class__.__name__}"
        log.exception("Email venta %s", envio.id_venta)
    finally:
        envio.intentos += 1
        envio.en_proceso = False
        db.commit()


def pdf_boleta(venta) -> tuple[bytes, str]:
    doc = venta.documento
    if not doc or doc.estado != EstadoEmision.emitido:
        raise ConflictoRegla("La boleta aún no está emitida")
    return boleta_pdf.generar(venta, doc), f"boleta-{doc.folio}.pdf"


def cambiar_email(db: Session, venta, email: str | None) -> None:
    """Registra o corrige el email del cliente y deja el envío pendiente (también sirve para reenviar)."""
    email = (email or "").strip() or None
    venta.email_cliente = email
    envio = db.scalar(select(EnvioEmail).where(EnvioEmail.id_venta == venta.id_venta))
    if envio and envio.en_proceso:
        raise ConflictoRegla("El email se está enviando en este momento; intente nuevamente en unos segundos")
    if email is None:
        if envio and envio.estado != EstadoSync.enviado:
            db.delete(envio)
        db.commit()
        return
    if envio:
        envio.destinatario, envio.estado, envio.intentos, envio.ultimo_error = email, EstadoSync.pendiente, 0, None
    elif venta.documento and venta.documento.estado == EstadoEmision.emitido:
        db.add(EnvioEmail(id_venta=venta.id_venta, destinatario=email))
    db.commit()
    envio = db.scalar(select(EnvioEmail).where(EnvioEmail.id_venta == venta.id_venta))
    if envio:
        procesar_email(db, envio.id_envio)


# --- Estado y reintentos ----------------------------------------------------------------


def _paso(estado: str, intentos: int = 0, error: str | None = None, fecha=None, simulado: bool = False, **extra):
    return {
        "estado": estado,
        "intentos": intentos,
        "ultimo_error": error,
        "fecha": fecha,
        "simulado": simulado,
        **extra,
    }


def _normal(estado_sync: EstadoSync, en_proceso: bool) -> str:
    if en_proceso:
        return "en_proceso"
    return {EstadoSync.enviado: "ok", EstadoSync.error: "error"}.get(estado_sync, "pendiente")


def estado_integraciones(venta) -> dict:
    """Estado de los tres pasos: ok | pendiente | en_proceso | error | no_aplica | no_solicitado."""
    doc, sync, envio = venta.documento, venta.sincronizacion, venta.envio_email
    if venta.estado != EstadoVenta.pagada or not doc:
        return {p: _paso("no_aplica") for p in PASOS}
    if doc.en_proceso:
        eb = "en_proceso"
    else:
        eb = {
            EstadoEmision.emitido: "ok",
            EstadoEmision.no_solicitado: "no_solicitado",
            EstadoEmision.error: "error",
            EstadoEmision.folio_asignado: "error" if doc.ultimo_error else "pendiente",
        }.get(doc.estado, "pendiente")
    boleta = _paso(eb, doc.intentos, doc.ultimo_error, doc.emitido, doc.simulado, folio=doc.folio)
    if sync:
        sl = _paso(_normal(sync.estado, sync.en_proceso), sync.intentos, sync.ultimo_error, sync.enviado, sync.simulado)
    else:
        sl = _paso("pendiente" if eb != "no_solicitado" else "no_solicitado")
    if envio:
        em = _paso(
            _normal(envio.estado, envio.en_proceso),
            envio.intentos,
            envio.ultimo_error,
            envio.enviado,
            envio.simulado,
            destinatario=envio.destinatario,
        )
    elif venta.email_cliente:
        em = _paso("pendiente" if eb != "no_solicitado" else "no_solicitado", destinatario=venta.email_cliente)
    else:
        em = _paso("no_aplica")
    return {"boleta": boleta, "softland": sl, "email": em}


def reintentar(db: Session, id_venta: int, paso: str = "todos") -> dict:
    """Reintenta el flujo completo o un paso. Los pasos ya completados no se repiten (idempotente)."""
    if paso not in (*PASOS, "todos"):
        raise ConflictoRegla(f"Paso desconocido: {paso}")
    venta = ventas.obtener(db, id_venta)
    doc = venta.documento
    if venta.estado != EstadoVenta.pagada or not doc:
        raise ConflictoRegla("Solo se reintentan integraciones de ventas pagadas")
    emitida = doc.estado == EstadoEmision.emitido
    if paso in ("softland", "email") and not emitida:
        raise ConflictoRegla("Primero debe emitirse la boleta: reintente la boleta o el flujo completo")
    if paso == "email" and not venta.email_cliente:
        raise ConflictoRegla("La venta no tiene email registrado")

    if paso in ("boleta", "todos") and not emitida:
        if doc.estado == EstadoEmision.no_solicitado:
            solicitar_boleta(db, venta)  # emite y continúa con Softland y email
        else:
            db.execute(
                update(DocumentoTributario)
                .where(DocumentoTributario.id_documento == doc.id_documento)
                .values(intentos=0)
            )
            db.commit()
            procesar_documento(db, doc.id_documento)
    venta = ventas.obtener(db, id_venta)
    if venta.documento.estado == EstadoEmision.emitido and paso != "boleta":
        _crear_pasos_siguientes(db, venta)
        db.commit()
        if paso in ("softland", "todos"):
            _reintentar_paso(db, SincronizacionERP, id_venta, procesar_erp, "id_sincronizacion")
        if paso in ("email", "todos") and venta.email_cliente:
            _reintentar_paso(db, EnvioEmail, id_venta, procesar_email, "id_envio")
    return estado_integraciones(ventas.obtener(db, id_venta))


def _reintentar_paso(db: Session, modelo, id_venta: int, procesar, pk: str) -> None:
    fila = db.scalar(select(modelo).where(modelo.id_venta == id_venta))
    if fila and fila.estado in SYNC_PENDIENTES:
        fila.intentos = 0
        db.commit()
        procesar(db, getattr(fila, pk))


def liberar_en_proceso(db: Session) -> int:
    """Al iniciar: libera pasos que quedaron tomados si el servidor se detuvo a mitad de un envío."""
    total = 0
    for modelo in (DocumentoTributario, SincronizacionERP, EnvioEmail):
        total += db.execute(update(modelo).where(modelo.en_proceso.is_(True)).values(en_proceso=False)).rowcount
    db.commit()
    return total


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
    emails = db.scalars(
        select(EnvioEmail.id_envio).where(
            EnvioEmail.estado.in_(SYNC_PENDIENTES), EnvioEmail.intentos < settings.cola_max_intentos
        )
    ).all()
    for i in emails:
        procesar_email(db, i)
    return {"boletas_procesadas": len(docs), "envios_erp_procesados": len(syncs), "emails_procesados": len(emails)}


def pendientes(db: Session) -> dict:
    docs = db.scalars(select(DocumentoTributario).where(DocumentoTributario.estado.in_(REINTENTABLES))).all()
    syncs = db.scalars(select(SincronizacionERP).where(SincronizacionERP.estado.in_(SYNC_PENDIENTES))).all()
    emails = db.scalars(select(EnvioEmail).where(EnvioEmail.estado.in_(SYNC_PENDIENTES))).all()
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
        "email": [
            {
                "id_venta": e.id_venta,
                "numero": ventas.numero_venta(e.id_venta),
                "estado": e.estado,
                "destinatario": e.destinatario,
                "intentos": e.intentos,
                "ultimo_error": e.ultimo_error,
            }
            for e in emails
        ],
    }


def reintentar_venta(db: Session, id_venta: int) -> dict:
    """Compatibilidad: reintenta el flujo completo."""
    return reintentar(db, id_venta, "todos")
