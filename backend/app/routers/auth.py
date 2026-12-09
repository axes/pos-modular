from fastapi import APIRouter

from app.deps import DB, CajeroBase
from app.schemas.organizacion import (
    CajaSeleccionadaOut,
    LoginAdminIn,
    LoginCajeroIn,
    OpcionesCajaOut,
    SeleccionarCajaIn,
    TokenAdminOut,
    TokenCajeroOut,
)
from app.services import auth

router = APIRouter(prefix="/api/v1", tags=["autenticación"])


@router.post("/auth/admin/login", response_model=TokenAdminOut, summary="Login de administrador (/admin)")
def login_admin(datos: LoginAdminIn, db: DB):
    return auth.login_admin(db, datos.username, datos.password)


@router.post("/auth/caja/login", response_model=TokenCajeroOut, summary="Paso 1 del cajero: usuario + PIN")
def login_cajero(datos: LoginCajeroIn, db: DB):
    return auth.login_cajero(db, datos.username, datos.pin)


@router.get("/caja/opciones", response_model=OpcionesCajaOut, summary="Paso 2: sucursales activas y sus cajas")
def opciones(usuario: CajeroBase, db: DB):
    return auth.opciones_caja(db, usuario)


@router.post(
    "/caja/seleccionar", response_model=CajaSeleccionadaOut, summary="Paso 3: elegir caja (entrega token de la caja)"
)
def seleccionar(datos: SeleccionarCajaIn, usuario: CajeroBase, db: DB):
    return auth.seleccionar_caja(db, usuario, datos.id_terminal)
