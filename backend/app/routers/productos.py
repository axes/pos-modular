"""Catálogo público de referencia (sin precios de sucursal ni stock)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.deps import DB
from app.schemas.producto import CategoriaOut, ProductoOut
from app.services import productos as svc

router = APIRouter(prefix="/api/v1", tags=["catálogo"])


@router.get("/categorias", response_model=list[CategoriaOut])
def listar_categorias(db: DB):
    return svc.listar_categorias(db)


@router.get("/productos", response_model=list[ProductoOut])
def listar_productos(db: DB, q: Annotated[str | None, Query(max_length=80)] = None, categoria: str | None = None):
    return [svc.producto_a_dict(p) for p in svc.buscar_productos(db, q, categoria)]


@router.get("/productos/codigo/{codigo}", response_model=ProductoOut, summary="Buscar por código de barras o SKU")
def por_codigo(codigo: str, db: DB):
    p = svc.por_codigo(db, codigo)
    if not p:
        raise HTTPException(404, "Código no encontrado en el catálogo")
    return svc.producto_a_dict(p)


@router.get("/productos/{id_producto}", response_model=ProductoOut)
def obtener_producto(id_producto: str, db: DB):
    p = svc.db_get_producto(db, id_producto)
    if not p:
        raise HTTPException(404, "Producto no encontrado")
    return svc.producto_a_dict(p)
