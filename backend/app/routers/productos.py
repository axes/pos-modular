from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.producto import CategoriaOut, ProductoOut
from app.services import productos as svc

router = APIRouter(prefix="/api/v1", tags=["productos"])
DB = Annotated[Session, Depends(get_db)]


@router.get("/categorias", response_model=list[CategoriaOut])
def listar_categorias(db: DB):
    return svc.listar_categorias(db)


@router.get("/productos", response_model=list[ProductoOut])
def listar_productos(
    db: DB,
    q: Annotated[str | None, Query(max_length=80, description="Texto en nombre o SKU")] = None,
    categoria: Annotated[str | None, Query(max_length=30)] = None,
    solo_vendibles: bool = False,
):
    return svc.buscar_productos(db, q=q, categoria=categoria, solo_vendibles=solo_vendibles)


@router.get("/productos/sku/{sku}", response_model=ProductoOut)
def producto_por_sku(sku: str, db: DB):
    producto = svc.obtener_por_sku(db, sku)
    if not producto:
        raise HTTPException(status_code=404, detail="Código no encontrado en el catálogo")
    return producto


@router.get("/productos/{id_producto}", response_model=ProductoOut)
def obtener_producto(id_producto: str, db: DB):
    producto = svc.obtener_producto(db, id_producto)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto
