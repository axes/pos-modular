"""API de la vista del cajero. Todo opera sobre el terminal y la sucursal de la sesión."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import DB, Cajero
from app.schemas.organizacion import SucursalOut, TerminalOut, UsuarioOut
from app.schemas.producto import ProductoStockOut
from app.schemas.venta import AbrirTurnoIn, AgregarItemIn, CantidadIn, CerrarTurnoIn, PagoIn, TurnoOut, VentaOut
from app.services import productos, turnos, ventas

router = APIRouter(prefix="/api/v1/caja", tags=["caja (cajero)"])


@router.get("/sesion", summary="Cajero, terminal, sucursal y turno abierto")
def sesion(s: Cajero, db: DB):
    t = turnos.abierto_del_terminal(db, s.terminal.id_terminal)
    return {
        "usuario": UsuarioOut.model_validate(s.usuario),
        "terminal": TerminalOut.model_validate(s.terminal),
        "sucursal": SucursalOut.model_validate(s.sucursal),
        "turno": TurnoOut.model_validate(turnos.resumen(db, t)) if t and t.id_usuario == s.usuario.id_usuario else None,
    }


@router.post("/turno", response_model=TurnoOut, status_code=status.HTTP_201_CREATED, summary="Abrir turno")
def abrir_turno(datos: AbrirTurnoIn, s: Cajero, db: DB):
    return turnos.resumen(db, turnos.abrir(db, s, datos.monto_inicial))


@router.post("/turno/cerrar", response_model=TurnoOut, summary="Cerrar turno con cuadratura de efectivo")
def cerrar_turno(datos: CerrarTurnoIn, s: Cajero, db: DB):
    return turnos.cerrar(db, s, datos.monto_contado)


@router.get("/catalogo", response_model=list[ProductoStockOut], summary="Catálogo con stock de la sucursal")
def catalogo(
    s: Cajero,
    db: DB,
    q: Annotated[str | None, Query(max_length=80)] = None,
    categoria: Annotated[str | None, Query(max_length=30)] = None,
    solo_vendibles: bool = False,
):
    return productos.catalogo_sucursal(db, s.sucursal.id_sucursal, q, categoria, solo_vendibles)


@router.post("/ventas", response_model=VentaOut, status_code=status.HTTP_201_CREATED)
def crear_venta(s: Cajero, db: DB):
    return ventas.venta_a_dict(ventas.crear(db, s))


@router.get("/ventas", response_model=list[VentaOut], summary="Ventas del turno abierto")
def ventas_turno(s: Cajero, db: DB):
    return [ventas.venta_a_dict(v) for v in ventas.listar_turno(db, s)]


@router.get("/ventas/{id_venta}", response_model=VentaOut)
def obtener_venta(id_venta: int, s: Cajero, db: DB):
    return ventas.venta_a_dict(ventas.obtener_de_cajero(db, s, id_venta))


@router.post("/ventas/{id_venta}/items", response_model=VentaOut, summary="Agregar unidades (id o SKU)")
def agregar_item(id_venta: int, datos: AgregarItemIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    return ventas.venta_a_dict(ventas.agregar_item(db, v, datos.id_producto, datos.sku, datos.cantidad))


@router.put("/ventas/{id_venta}/items/{id_producto}", response_model=VentaOut, summary="Fijar cantidad (0 elimina)")
def fijar_cantidad(id_venta: int, id_producto: str, datos: CantidadIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    return ventas.venta_a_dict(ventas.fijar_cantidad(db, v, id_producto, datos.cantidad))


@router.delete("/ventas/{id_venta}/items/{id_producto}", response_model=VentaOut)
def quitar_item(id_venta: int, id_producto: str, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    return ventas.venta_a_dict(ventas.fijar_cantidad(db, v, id_producto, 0))


@router.post("/ventas/{id_venta}/cancelar", response_model=VentaOut)
def cancelar_venta(id_venta: int, s: Cajero, db: DB):
    return ventas.venta_a_dict(ventas.cancelar(db, ventas.obtener_de_cajero(db, s, id_venta)))


@router.post(
    "/ventas/{id_venta}/pagar",
    response_model=VentaOut,
    summary="Pago SIMULADO; si se aprueba descuenta el stock de la sucursal",
)
def pagar(id_venta: int, datos: PagoIn, s: Cajero, db: DB):
    v = ventas.obtener_de_cajero(db, s, id_venta)
    venta, _ = ventas.pagar(db, v, datos.medio, datos.resultado, datos.clave_idempotencia)
    return ventas.venta_a_dict(venta)
