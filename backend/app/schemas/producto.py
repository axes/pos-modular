from pydantic import BaseModel, ConfigDict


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
    imagen_ref: str | None


class ProductoStockOut(ProductoOut):
    stock: int
    disponibilidad: str  # disponible | pocas | agotado
