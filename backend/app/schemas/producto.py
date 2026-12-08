from pydantic import BaseModel, ConfigDict

from app.models import Disponibilidad


class CategoriaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_categoria: str
    nombre: str


class ProductoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_producto: str
    sku: str
    nombre: str
    id_categoria: str
    precio: int
    disponibilidad: Disponibilidad
    imagen_ref: str | None
