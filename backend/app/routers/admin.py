"""API de administración (/admin): sucursales, terminales, usuarios, stock, turnos y ventas."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.deps import DB, Admin, admin_actual
from app.models import EstadoSucursal, EstadoTurno, EstadoVenta, Perfil, TipoMovimiento
from app.schemas.organizacion import (
    SucursalCambios,
    SucursalIn,
    SucursalOut,
    TerminalCambios,
    TerminalIn,
    TerminalOut,
    UsuarioCambios,
    UsuarioIn,
    UsuarioOut,
)
from app.schemas.producto import ProductoStockOut
from app.schemas.stock import AjusteStockIn, MovimientoOut
from app.schemas.venta import AnularIn, ResumenSucursal, TurnoOut, VentaOut
from app.services import stock, sucursales, turnos, usuarios, ventas

router = APIRouter(prefix="/api/v1/admin", tags=["administración"], dependencies=[Depends(admin_actual)])


@router.get("/yo", response_model=UsuarioOut)
def yo(admin: Admin):
    return admin


# --- Sucursales y terminales ---------------------------------------------------


@router.get("/sucursales", response_model=list[SucursalOut])
def listar_sucursales(db: DB, estado: EstadoSucursal | None = None):
    return sucursales.listar(db, estado)


@router.post("/sucursales", response_model=SucursalOut, status_code=status.HTTP_201_CREATED)
def crear_sucursal(datos: SucursalIn, db: DB):
    return sucursales.crear(db, **datos.model_dump())


@router.get("/sucursales/{id_sucursal}", response_model=SucursalOut)
def obtener_sucursal(id_sucursal: int, db: DB):
    return sucursales.obtener(db, id_sucursal)


@router.patch("/sucursales/{id_sucursal}", response_model=SucursalOut, summary="Editar, cerrar o reabrir")
def actualizar_sucursal(id_sucursal: int, datos: SucursalCambios, db: DB):
    return sucursales.actualizar(db, id_sucursal, datos.model_dump(exclude_unset=True))


@router.get("/sucursales/{id_sucursal}/terminales", response_model=list[TerminalOut])
def listar_terminales(id_sucursal: int, db: DB):
    sucursales.obtener(db, id_sucursal)
    return sucursales.listar_terminales(db, id_sucursal)


@router.post("/sucursales/{id_sucursal}/terminales", response_model=TerminalOut, status_code=status.HTTP_201_CREATED)
def crear_terminal(id_sucursal: int, datos: TerminalIn, db: DB):
    return sucursales.crear_terminal(db, id_sucursal, datos.nombre, datos.tipo)


@router.patch("/terminales/{id_terminal}", response_model=TerminalOut)
def actualizar_terminal(id_terminal: int, datos: TerminalCambios, db: DB):
    return sucursales.actualizar_terminal(db, id_terminal, datos.model_dump(exclude_unset=True))


# --- Usuarios ------------------------------------------------------------------


@router.get("/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(db: DB, perfil: Perfil | None = None):
    return usuarios.listar(db, perfil)


@router.post("/usuarios", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def crear_usuario(datos: UsuarioIn, db: DB):
    return usuarios.crear(db, datos.username, datos.nombre, datos.perfil, datos.password, datos.pin)


@router.patch("/usuarios/{id_usuario}", response_model=UsuarioOut, summary="Editar, activar/desactivar o cambiar PIN")
def actualizar_usuario(id_usuario: int, datos: UsuarioCambios, db: DB, admin: Admin):
    return usuarios.actualizar(db, id_usuario, datos.model_dump(exclude_unset=True), admin)


# --- Stock ---------------------------------------------------------------------


@router.get("/sucursales/{id_sucursal}/stock", response_model=list[ProductoStockOut])
def ver_stock(
    id_sucursal: int,
    db: DB,
    q: Annotated[str | None, Query(max_length=80)] = None,
    categoria: Annotated[str | None, Query(max_length=30)] = None,
):
    return stock.stock_sucursal(db, id_sucursal, q, categoria)


@router.post(
    "/sucursales/{id_sucursal}/stock/ajustes",
    response_model=list[MovimientoOut],
    status_code=status.HTTP_201_CREATED,
    summary="Asignación inicial, incremento o decremento (con motivo)",
)
def ajustar_stock(id_sucursal: int, datos: AjusteStockIn, db: DB, admin: Admin):
    movs = stock.registrar_ajuste(
        db,
        id_sucursal,
        datos.tipo,
        [(i.id_producto, i.cantidad) for i in datos.items],
        admin.id_usuario,
        datos.motivo,
        datos.observacion,
    )
    return [_mov(m, admin.nombre) for m in movs]


@router.get("/sucursales/{id_sucursal}/stock/movimientos", response_model=list[MovimientoOut])
def movimientos(
    id_sucursal: int,
    db: DB,
    id_producto: str | None = None,
    tipo: TipoMovimiento | None = None,
    limite: Annotated[int, Query(ge=1, le=1000)] = 200,
):
    sucursales.obtener(db, id_sucursal)
    return [
        _mov(m, m.usuario.nombre if m.usuario else None)
        for m in stock.listar_movimientos(db, id_sucursal, id_producto, tipo, limite)
    ]


def _mov(m, usuario: str | None) -> dict:
    return {
        "id_movimiento": m.id_movimiento,
        "id_sucursal": m.id_sucursal,
        "id_producto": m.id_producto,
        "producto": m.producto.nombre,
        "tipo": m.tipo,
        "cantidad": m.cantidad,
        "saldo": m.saldo,
        "motivo": m.motivo,
        "observacion": m.observacion,
        "usuario": usuario,
        "id_venta": m.id_venta,
        "fecha": m.fecha,
    }


# --- Turnos y ventas -----------------------------------------------------------------


@router.get("/turnos", response_model=list[TurnoOut])
def listar_turnos(db: DB, id_sucursal: int | None = None, estado: EstadoTurno | None = None):
    return [turnos.resumen(db, t) for t in turnos.listar(db, id_sucursal, estado)]


@router.get("/turnos/{id_turno}", response_model=TurnoOut)
def obtener_turno(id_turno: int, db: DB):
    return turnos.resumen(db, turnos.obtener(db, id_turno))


@router.get("/ventas", response_model=list[VentaOut])
def listar_ventas(
    db: DB,
    id_sucursal: int | None = None,
    id_turno: int | None = None,
    estado: EstadoVenta | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    limite: Annotated[int, Query(ge=1, le=2000)] = 500,
):
    return [ventas.venta_a_dict(v) for v in ventas.listar(db, id_sucursal, id_turno, estado, desde, hasta, limite)]


@router.get("/ventas/{id_venta}", response_model=VentaOut)
def obtener_venta(id_venta: int, db: DB):
    return ventas.venta_a_dict(ventas.obtener(db, id_venta))


@router.post("/ventas/{id_venta}/anular", response_model=VentaOut, summary="Anular venta pagada y reponer stock")
def anular_venta(id_venta: int, datos: AnularIn, db: DB, admin: Admin):
    return ventas.venta_a_dict(ventas.anular(db, id_venta, datos.motivo, admin))


@router.get("/sucursales/{id_sucursal}/resumen", response_model=ResumenSucursal)
def resumen_sucursal(id_sucursal: int, db: DB):
    sucursales.obtener(db, id_sucursal)
    return ventas.resumen_sucursal(db, id_sucursal)
