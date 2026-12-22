"""Vista del cajero. Opera sobre la sucursal y la caja elegidas en la sesión."""

from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.config import settings
from app.deps import DB, Cajero
from app.schemas.organizacion import SucursalOut, TerminalOut, UsuarioOut
from app.schemas.producto import ItemSurtidoOut
from app.schemas.venta import (
    AbrirTurnoIn,
    AgregarItemIn,
    BoletaIn,
    CantidadIn,
    CerrarTurnoIn,
    DocumentoOut,
    EmailIn,
    PagoIn,
    PrecioIn,
    ReintentoOut,
    TurnoOut,
    VentaOut,
)
from app.services import documentos, turnos, ventas
from app.services import productos as cat

router = APIRouter(prefix="/api/v1/caja", tags=["caja (cajero)"])


@router.get("/emisor", summary="Datos públicos del emisor para imprimir la boleta")
def emisor(_: Cajero):
    s = settings
    return {
        "rut": s.dte_rut_emisor,
        "razon_social": s.dte_razon_social,
        "giro": s.dte_giro,
        "direccion": s.dte_direccion,
        "comuna": s.dte_comuna,
        "ciudad": s.dte_ciudad,
        "tipo_dte": s.dte_tipo,
    }


@router.get("/sesion", summary="Cajero, caja, sucursal y turno")
def sesion(s: Cajero, db: DB):
    t = turnos.abierto_del_terminal(db, s.terminal.id_terminal)
    return {
        "usuario": UsuarioOut.model_validate(s.usuario),
        "terminal": TerminalOut.model_validate(s.terminal),
        "sucursal": SucursalOut.model_validate(s.sucursal),
        "turno": TurnoOut.model_validate(turnos.resumen(db, t)) if t and t.id_usuario == s.usuario.id_usuario else None,
    }


@router.post(
    "/turno", response_model=TurnoOut, status_code=status.HTTP_201_CREATED, summary="Iniciar caja (monto opcional)"
)
def abrir_turno(datos: AbrirTurnoIn, s: Cajero, db: DB):
    return turnos.resumen(db, turnos.abrir(db, s, datos.monto_inicial))


@router.post("/turno/cerrar", response_model=TurnoOut, summary="Cerrar caja (cuadratura opcional)")
def cerrar_turno(datos: CerrarTurnoIn, s: Cajero, db: DB):
    return turnos.cerrar(db, s, datos.monto_contado)


@router.get("/catalogo", response_model=list[ItemSurtidoOut], summary="Surtido de la sucursal con precio y stock")
def catalogo(
    s: Cajero,
    db: DB,
    q: Annotated[str | None, Query(max_length=80)] = None,
    categoria: Annotated[str | None, Query(max_length=30)] = None,
    solo_con_stock: bool = False,
):
    return [cat.ps_a_dict(ps) for ps in cat.surtido(db, s.sucursal.id_sucursal, q, categoria, True, solo_con_stock)]


@router.post("/ventas", response_model=VentaOut, status_code=status.HTTP_201_CREATED)
def crear_venta(s: Cajero, db: DB):
    return ventas.venta_a_dict(ventas.crear(db, s))


@router.get("/ventas", response_model=list[VentaOut], summary="Ventas del turno")
def ventas_turno(s: Cajero, db: DB):
    return [ventas.venta_a_dict(v) for v in ventas.listar_turno(db, s)]


@router.get("/ventas/{id_venta}", response_model=VentaOut)
def obtener_venta(id_venta: int, s: Cajero, db: DB):
    return ventas.venta_a_dict(ventas.obtener_de_cajero(db, s, id_venta))


@router.post("/ventas/{id_venta}/items", response_model=VentaOut, summary="Agregar (id o código de barras/SKU)")
def agregar_item(id_venta: int, datos: AgregarItemIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    venta, avisos = ventas.agregar_item(db, v, datos.id_producto, datos.codigo, datos.cantidad)
    return ventas.venta_a_dict(venta, avisos)


@router.put("/ventas/{id_venta}/items/{id_producto}", response_model=VentaOut, summary="Fijar cantidad (0 elimina)")
def fijar_cantidad(id_venta: int, id_producto: str, datos: CantidadIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    venta, avisos = ventas.fijar_cantidad(db, v, id_producto, datos.cantidad)
    return ventas.venta_a_dict(venta, avisos)


@router.delete("/ventas/{id_venta}/items/{id_producto}", response_model=VentaOut)
def quitar_item(id_venta: int, id_producto: str, s: Cajero, db: DB):
    venta, _ = ventas.fijar_cantidad(db, ventas.obtener_de_cajero(db, s, id_venta), id_producto, 0)
    return ventas.venta_a_dict(venta)


@router.put(
    "/ventas/{id_venta}/items/{id_producto}/precio",
    response_model=VentaOut,
    summary="Cambiar precio unitario (descuento adicional requiere usuario y PIN de administrador)",
)
def cambiar_precio(id_venta: int, id_producto: str, datos: PrecioIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    aut = datos.autorizacion.model_dump() if datos.autorizacion else None
    return ventas.venta_a_dict(ventas.cambiar_precio(db, s, v, id_producto, datos.precio_unitario, aut, datos.motivo))


@router.post("/ventas/{id_venta}/cancelar", response_model=VentaOut)
def cancelar_venta(id_venta: int, s: Cajero, db: DB):
    return ventas.venta_a_dict(ventas.cancelar(db, ventas.obtener_de_cajero(db, s, id_venta)))


@router.post(
    "/ventas/{id_venta}/pagar", response_model=VentaOut, summary="PAGAR: tarjeta (código Transbank) o efectivo"
)
def pagar(id_venta: int, datos: PagoIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    return ventas.venta_a_dict(ventas.pagar(db, v, datos.model_dump()))


@router.post("/ventas/{id_venta}/boleta", response_model=DocumentoOut, summary="Generar boleta (Blueline)")
def generar_boleta(id_venta: int, datos: BoletaIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    return ventas.documento_a_dict(documentos.solicitar_boleta(db, v, datos.email_cliente))


@router.get("/ventas/{id_venta}/boleta", response_model=DocumentoOut | None, summary="Estado de la boleta")
def estado_boleta(id_venta: int, s: Cajero, db: DB):
    return ventas.documento_a_dict(ventas.obtener_de_cajero(db, s, id_venta).documento)


@router.get("/ventas/{id_venta}/boleta.pdf", summary="Boleta en PDF (impresión simulada)")
def boleta_pdf(id_venta: int, s: Cajero, db: DB) -> Response:
    contenido, nombre = documentos.pdf_boleta(ventas.obtener_de_cajero(db, s, id_venta))
    return Response(
        contenido, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{nombre}"'}
    )


@router.post("/ventas/{id_venta}/email", response_model=VentaOut, summary="Registrar o corregir el email y (re)enviar")
def email(id_venta: int, datos: EmailIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    documentos.cambiar_email(db, v, datos.email_cliente)
    return ventas.venta_a_dict(ventas.obtener(db, id_venta))


@router.post(
    "/ventas/{id_venta}/integraciones/reintentar",
    response_model=ReintentoOut,
    summary="Reintentar el flujo o un paso de una venta de esta caja",
)
def reintentar(
    id_venta: int,
    s: Cajero,
    db: DB,
    paso: Annotated[str, Query(pattern="^(todos|boleta|softland|email)$")] = "todos",
):
    ventas.obtener_de_cajero(db, s, id_venta)
    integraciones = documentos.reintentar(db, id_venta, paso)
    return {
        "integraciones": integraciones,
        "documento": ventas.documento_a_dict(ventas.obtener(db, id_venta).documento),
    }
