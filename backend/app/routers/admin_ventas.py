"""Administración: turnos, ventas, anulaciones, observaciones, integraciones e informe del evento."""

from datetime import date
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Response

from app.deps import DB, Admin, admin_actual
from app.models import EstadoTurno, EstadoVenta
from app.schemas.venta import AnularIn, EmailIn, ReintentoOut, ReporteOut, RevisionIn, TurnoOut, VentaOut
from app.services import documentos, reportes, turnos, ventas

router = APIRouter(prefix="/api/v1/admin", tags=["admin · ventas e informes"], dependencies=[Depends(admin_actual)])


@router.get("/turnos", response_model=list[TurnoOut])
def listar_turnos(db: DB, id_sucursal: int | None = None, estado: EstadoTurno | None = None):
    return [turnos.resumen(db, t) for t in turnos.listar(db, id_sucursal, estado)]


@router.get("/ventas", response_model=list[VentaOut])
def listar_ventas(
    db: DB,
    id_sucursal: int | None = None,
    id_turno: int | None = None,
    estado: EstadoVenta | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    con_observacion: bool | None = None,
    limite: Annotated[int, Query(ge=1, le=5000)] = 500,
):
    return [
        ventas.venta_a_dict(v)
        for v in ventas.listar(db, id_sucursal, id_turno, estado, desde, hasta, con_observacion, limite)
    ]


@router.get("/ventas/{id_venta}", response_model=VentaOut)
def obtener_venta(id_venta: int, db: DB):
    return ventas.venta_a_dict(ventas.obtener(db, id_venta))


@router.post(
    "/ventas/{id_venta}/anular",
    response_model=VentaOut,
    summary="Anular una venta pagada por el total (PIN de autorización; nota de crédito si tiene boleta)",
)
def anular_venta(id_venta: int, datos: AnularIn, db: DB, admin: Admin):
    v, avisos = ventas.anular(
        db,
        id_venta,
        datos.motivo,
        admin,
        devolver_stock=datos.devolver_stock,
        pin_autorizacion=datos.pin_autorizacion,
        folio_nota_credito=datos.folio_nota_credito,
    )
    return ventas.venta_a_dict(v, avisos)


@router.post(
    "/ventas/{id_venta}/observacion/revisar", response_model=VentaOut, summary="Marcar observación como revisada"
)
def revisar_observacion(id_venta: int, datos: RevisionIn, db: DB):
    return ventas.venta_a_dict(ventas.revisar_observacion(db, id_venta, datos.nota))


@router.get("/integraciones/pendientes", summary="Boletas y envíos a Softland pendientes o con error")
def pendientes(db: DB):
    return documentos.pendientes(db)


@router.post("/integraciones/procesar", summary="Procesar la cola ahora")
def procesar(db: DB):
    return documentos.procesar_cola(db)


Paso = Annotated[str, Query(pattern="^(todos|boleta|softland|email)$", description="Flujo completo o un paso")]


@router.post(
    "/ventas/{id_venta}/integraciones/reintentar",
    response_model=ReintentoOut,
    summary="Reintentar el flujo (boleta → Softland → email) o un paso; los pasos completados no se repiten",
)
def reintentar(id_venta: int, db: DB, paso: Paso = "todos"):
    return _reintento(db, id_venta, paso)


def _reintento(db, id_venta: int, paso: str) -> dict:
    integraciones = documentos.reintentar(db, id_venta, paso)
    return {
        "integraciones": integraciones,
        "documento": ventas.documento_a_dict(ventas.obtener(db, id_venta).documento),
    }


@router.post("/ventas/{id_venta}/email", response_model=VentaOut, summary="Registrar o corregir el email y (re)enviar")
def email(id_venta: int, datos: EmailIn, db: DB):
    v = ventas.obtener(db, id_venta)
    documentos.cambiar_email(db, v, datos.email_cliente)
    return ventas.venta_a_dict(ventas.obtener(db, id_venta))


@router.get("/ventas/{id_venta}/boleta.pdf", summary="Boleta en PDF (impresión simulada)")
def boleta_admin_pdf(id_venta: int, db: DB):
    return _pdf(ventas.obtener(db, id_venta))


def _pdf(v) -> Response:
    contenido, nombre = documentos.pdf_boleta(v)
    return Response(
        contenido, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{nombre}"'}
    )


@router.get("/sucursales/{id_sucursal}/reporte", response_model=ReporteOut, summary="Informe del evento (dashboard)")
def reporte(id_sucursal: int, db: DB):
    return reportes.reporte(db, id_sucursal)


@router.get("/sucursales/{id_sucursal}/reporte.xlsx", summary="Exportar informe a Excel")
def reporte_xlsx(id_sucursal: int, db: DB):
    contenido, nombre = reportes.exportar_xlsx(db, id_sucursal)
    return Response(
        contenido,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(nombre)}"},
    )
