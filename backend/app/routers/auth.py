from fastapi import APIRouter

from app.deps import DB
from app.schemas.organizacion import LoginAdminIn, LoginCajeroIn, TerminalPublico, TokenAdminOut, TokenCajeroOut
from app.services import auth, sucursales

router = APIRouter(prefix="/api/v1", tags=["autenticación"])


@router.post("/auth/admin/login", response_model=TokenAdminOut, summary="Login de administrador (/admin)")
def login_admin(datos: LoginAdminIn, db: DB):
    return auth.login_admin(db, datos.username, datos.password)


@router.post("/auth/caja/login", response_model=TokenCajeroOut, summary="Login de cajero con PIN en un terminal")
def login_cajero(datos: LoginCajeroIn, db: DB):
    return auth.login_cajero(db, datos.username, datos.pin, datos.id_terminal)


@router.get(
    "/terminales",
    response_model=list[TerminalPublico],
    summary="Terminales activos (para configurar cada PC como Caja 1, Caja 2…)",
)
def terminales(db: DB):
    return [
        {
            "id_terminal": t.id_terminal,
            "nombre": t.nombre,
            "tipo": t.tipo,
            "id_sucursal": t.id_sucursal,
            "sucursal": t.sucursal.nombre,
        }
        for t in sucursales.listar_terminales(db, solo_activos=True)
    ]
