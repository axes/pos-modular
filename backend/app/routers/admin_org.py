"""Administración: sucursales, cajas, usuarios y PIN de autorización."""

from fastapi import APIRouter, Depends, status

from app.deps import DB, Admin, admin_actual
from app.models import EstadoSucursal, Perfil
from app.schemas.organizacion import (
    AdminOut,
    PinAutorizacionIn,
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
from app.services import auth, sucursales, usuarios

router = APIRouter(prefix="/api/v1/admin", tags=["admin · organización"], dependencies=[Depends(admin_actual)])


@router.get("/yo", response_model=AdminOut)
def yo(admin: Admin):
    return admin


@router.post("/yo/pin-autorizacion", response_model=AdminOut, summary="Definir/rotar PIN para autorizar descuentos")
def pin_autorizacion(datos: PinAutorizacionIn, admin: Admin, db: DB):
    auth.definir_pin_autorizacion(db, admin, datos.pin, datos.horas)
    return admin


@router.get("/sucursales", response_model=list[SucursalOut])
def listar_sucursales(db: DB, estado: EstadoSucursal | None = None):
    return sucursales.listar(db, estado)


@router.post(
    "/sucursales",
    response_model=SucursalOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear sucursal (opcional: copiar configuración de otra)",
)
def crear_sucursal(datos: SucursalIn, db: DB):
    d = datos.model_dump()
    return sucursales.crear(db, {k: v for k, v in d.items() if k != "copiar_de"}, d["copiar_de"])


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


@router.get("/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(db: DB, perfil: Perfil | None = None):
    return usuarios.listar(db, perfil)


@router.post("/usuarios", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def crear_usuario(datos: UsuarioIn, db: DB):
    return usuarios.crear(db, datos.username, datos.nombre, datos.perfil, datos.password, datos.pin)


@router.patch("/usuarios/{id_usuario}", response_model=UsuarioOut, summary="Editar, activar/desactivar o cambiar PIN")
def actualizar_usuario(id_usuario: int, datos: UsuarioCambios, db: DB, admin: Admin):
    return usuarios.actualizar(db, id_usuario, datos.model_dump(exclude_unset=True), admin)
