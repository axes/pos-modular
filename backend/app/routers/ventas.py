from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import EstadoVenta
from app.schemas.venta import AgregarItemIn, CantidadIn, CrearVentaIn, VentaOut
from app.services import ventas as svc

router = APIRouter(prefix="/api/v1/ventas", tags=["ventas"])
DB = Annotated[Session, Depends(get_db)]


@router.post("", response_model=VentaOut, status_code=status.HTTP_201_CREATED)
def crear(datos: CrearVentaIn, db: DB):
    return svc.venta_a_dict(svc.crear_venta(db, datos.id_caja, datos.origen, datos.id_usuario))


@router.get("", response_model=list[VentaOut])
def listar(db: DB, id_caja: int | None = None, estado: EstadoVenta | None = None):
    return [svc.venta_a_dict(v) for v in svc.listar_ventas(db, id_caja, estado)]


@router.get("/{id_venta}", response_model=VentaOut)
def obtener(id_venta: int, db: DB):
    return svc.venta_a_dict(svc.obtener_venta(db, id_venta))


@router.post("/{id_venta}/items", response_model=VentaOut, summary="Agregar unidades (por id o por SKU)")
def agregar_item(id_venta: int, datos: AgregarItemIn, db: DB):
    return svc.venta_a_dict(svc.agregar_item(db, id_venta, datos.id_producto, datos.sku, datos.cantidad))


@router.put("/{id_venta}/items/{id_producto}", response_model=VentaOut, summary="Fijar cantidad (0 elimina)")
def fijar_cantidad(id_venta: int, id_producto: str, datos: CantidadIn, db: DB):
    return svc.venta_a_dict(svc.fijar_cantidad(db, id_venta, id_producto, datos.cantidad))


@router.delete("/{id_venta}/items/{id_producto}", response_model=VentaOut)
def quitar_item(id_venta: int, id_producto: str, db: DB):
    return svc.venta_a_dict(svc.quitar_item(db, id_venta, id_producto))


@router.post("/{id_venta}/cancelar", response_model=VentaOut)
def cancelar(id_venta: int, db: DB):
    return svc.venta_a_dict(svc.cancelar_venta(db, id_venta))
