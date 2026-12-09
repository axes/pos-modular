from pydantic import BaseModel, ConfigDict, Field


class CategoriaIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=60)
    id_categoria: str | None = Field(default=None, max_length=30, pattern=r"^[a-z0-9-]+$")
    orden: int = 0


class CategoriaCambios(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=60)
    orden: int | None = None
    activa: bool | None = None


class CategoriaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_categoria: str
    nombre: str
    orden: int
    activa: bool


class ProductoIn(BaseModel):
    sku: str = Field(min_length=2, max_length=40)
    nombre: str = Field(min_length=2, max_length=160)
    id_categoria: str | None = Field(default=None, max_length=30)
    codigo_barras: str | None = Field(default=None, max_length=40)
    precio: int = Field(default=0, ge=0, le=100_000_000)


class ProductoCambios(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=40)
    nombre: str | None = Field(default=None, min_length=2, max_length=160)
    id_categoria: str | None = Field(default=None, max_length=30)
    codigo_barras: str | None = Field(default=None, max_length=40)
    precio: int | None = Field(default=None, ge=0, le=100_000_000)
    activo: bool | None = None


class ProductoOut(BaseModel):
    id_producto: str
    sku: str
    codigo_barras: str | None
    nombre: str
    id_categoria: str | None
    precio: int
    imagen_ref: str | None
    imagen_url: str | None
    activo: bool


class ItemSurtidoOut(BaseModel):
    """Producto en el surtido de una sucursal con su precio y stock vigentes."""

    id_producto: str
    sku: str
    codigo_barras: str | None
    nombre: str
    id_categoria: str | None
    imagen_ref: str | None
    imagen_url: str | None
    stock: int
    disponibilidad: str
    precio_normal: int
    precio_evento: int | None
    precio: int  # precio que se cobra
    visible: bool


class SurtidoCambios(BaseModel):
    precio_normal: int | None = Field(default=None, ge=0, le=100_000_000)
    precio_evento: int | None = Field(default=None, ge=0, le=100_000_000, description="null = sin precio de evento")
    visible: bool | None = None
