from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import EstadoCaja
from app.schemas.venta import AbrirCajaIn, CajaOut, ResumenCaja
from app.services import cajas as svc

router = APIRouter(prefix="/api/v1/cajas", tags=["cajas"])
DB = Annotated[Session, Depends(get_db)]


@router.post("", response_model=CajaOut, status_code=status.HTTP_201_CREATED, summary="Abrir caja en un terminal")
def abrir(datos: AbrirCajaIn, db: DB):
    return svc.abrir_caja(db, datos.terminal, datos.id_usuario)


@router.get("", response_model=list[CajaOut])
def listar(db: DB, estado: EstadoCaja | None = None):
    return svc.listar_cajas(db, estado)


@router.get("/{id_caja}", response_model=ResumenCaja, summary="Estado y resumen de ventas de la caja")
def resumen(id_caja: int, db: DB):
    return svc.resumen_caja(db, id_caja)


@router.post("/{id_caja}/cerrar", response_model=CajaOut)
def cerrar(id_caja: int, db: DB):
    return svc.cerrar_caja(db, id_caja)
