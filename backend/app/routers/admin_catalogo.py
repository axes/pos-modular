"""Administración: catálogo maestro, surtido por sucursal, stock y cargas Excel."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status

from app.deps import DB, Admin, admin_actual
from app.errors import DatoInvalido
from app.models import TipoMovimiento
from app.schemas.producto import (
    CategoriaCambios,
    CategoriaIn,
    CategoriaOut,
    ItemSurtidoOut,
    ProductoCambios,
    ProductoIn,
    ProductoOut,
    SurtidoCambios,
)
from app.schemas.stock import AjusteStockIn, MovimientoOut, ResultadoCarga
from app.services import cargas, catalogo, stock, sucursales, surtido
from app.services import productos as cat

router = APIRouter(prefix="/api/v1/admin", tags=["admin · catálogo y stock"], dependencies=[Depends(admin_actual)])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MAX_ARCHIVO = 5 * 1024 * 1024


async def _leer(archivo: UploadFile) -> bytes:
    contenido = await archivo.read(MAX_ARCHIVO + 1)
    if len(contenido) > MAX_ARCHIVO:
        raise DatoInvalido("El archivo supera 5 MB")
    return contenido


# --- Categorías y productos -------------------------------------------------------------


@router.get("/categorias", response_model=list[CategoriaOut])
def listar_categorias(db: DB):
    return cat.listar_categorias(db, solo_activas=False)


@router.post("/categorias", response_model=CategoriaOut, status_code=status.HTTP_201_CREATED)
def crear_categoria(datos: CategoriaIn, db: DB):
    return catalogo.crear_categoria(db, datos.nombre, datos.id_categoria, datos.orden)


@router.patch("/categorias/{id_categoria}", response_model=CategoriaOut)
def actualizar_categoria(id_categoria: str, datos: CategoriaCambios, db: DB):
    return catalogo.actualizar_categoria(db, id_categoria, datos.model_dump(exclude_unset=True))


@router.get("/productos", response_model=list[ProductoOut])
def listar_productos(
    db: DB,
    q: Annotated[str | None, Query(max_length=80)] = None,
    categoria: str | None = None,
    incluir_inactivos: bool = True,
):
    return [cat.producto_a_dict(p) for p in cat.buscar_productos(db, q, categoria, incluir_inactivos)]


@router.post("/productos", response_model=ProductoOut, status_code=status.HTTP_201_CREATED)
def crear_producto(datos: ProductoIn, db: DB):
    return cat.producto_a_dict(catalogo.crear_producto(db, datos.model_dump()))


@router.patch("/productos/{id_producto}", response_model=ProductoOut)
def actualizar_producto(id_producto: str, datos: ProductoCambios, db: DB):
    return cat.producto_a_dict(catalogo.actualizar_producto(db, id_producto, datos.model_dump(exclude_unset=True)))


@router.post("/productos/{id_producto}/imagen", response_model=ProductoOut, summary="Subir imagen (JPG/PNG/WEBP, 3 MB)")
async def subir_imagen(id_producto: str, db: DB, archivo: UploadFile = File(...)):
    contenido = await archivo.read(catalogo.MAX_IMAGEN + 1)
    return cat.producto_a_dict(catalogo.guardar_imagen(db, id_producto, contenido, archivo.content_type or ""))


@router.post("/productos/importar", summary="Importar maestro (SKU, Nombre, Categoría, Código de barras, Precio)")
async def importar_productos(db: DB, archivo: UploadFile = File(...), confirmar: bool = Form(False)):
    return catalogo.importar_maestro(db, await _leer(archivo), archivo.filename or "", confirmar)


# --- Surtido y stock por sucursal -------------------------------------------------------


@router.get(
    "/sucursales/{id_sucursal}/surtido", response_model=list[ItemSurtidoOut], summary="Surtido con precio y stock"
)
def ver_surtido(
    id_sucursal: int, db: DB, q: Annotated[str | None, Query(max_length=80)] = None, categoria: str | None = None
):
    sucursales.obtener(db, id_sucursal)
    return [cat.ps_a_dict(ps) for ps in cat.surtido(db, id_sucursal, q, categoria, solo_visibles=False)]


@router.put(
    "/sucursales/{id_sucursal}/surtido/{id_producto}",
    response_model=ItemSurtidoOut,
    summary="Agregar al surtido o cambiar precio normal/evento y visibilidad",
)
def configurar_surtido(id_sucursal: int, id_producto: str, datos: SurtidoCambios, db: DB):
    return cat.ps_a_dict(surtido.configurar(db, id_sucursal, id_producto, datos.model_dump(exclude_unset=True)))


@router.delete(
    "/sucursales/{id_sucursal}/surtido/{id_producto}", summary="Quitar del surtido (u ocultar si tuvo movimientos)"
)
def quitar_surtido(id_sucursal: int, id_producto: str, db: DB):
    return surtido.quitar(db, id_sucursal, id_producto)


@router.post(
    "/sucursales/{id_sucursal}/stock/ajustes",
    response_model=list[MovimientoOut],
    status_code=status.HTTP_201_CREATED,
    summary="Asignación inicial, incremento o decremento (con motivo)",
)
def ajustar_stock(id_sucursal: int, datos: AjusteStockIn, db: DB, admin: Admin):
    movs = stock.registrar_ajuste(
        db,
        id_sucursal,
        datos.tipo,
        [(i.id_producto, i.cantidad) for i in datos.items],
        admin.id_usuario,
        datos.motivo,
        datos.observacion,
        datos.documento_referencia,
    )
    return [_mov(m, admin.nombre) for m in movs]


@router.get("/sucursales/{id_sucursal}/stock/movimientos", response_model=list[MovimientoOut])
def movimientos(
    id_sucursal: int,
    db: DB,
    id_producto: str | None = None,
    tipo: TipoMovimiento | None = None,
    limite: Annotated[int, Query(ge=1, le=5000)] = 500,
):
    sucursales.obtener(db, id_sucursal)
    return [
        _mov(m, m.usuario.nombre if m.usuario else None)
        for m in stock.listar_movimientos(db, id_sucursal, id_producto, tipo, limite)
    ]


def _mov(m, usuario):
    return {
        "id_movimiento": m.id_movimiento,
        "id_sucursal": m.id_sucursal,
        "id_producto": m.id_producto,
        "producto": m.producto.nombre,
        "tipo": m.tipo,
        "cantidad": m.cantidad,
        "saldo": m.saldo,
        "motivo": m.motivo,
        "observacion": m.observacion,
        "documento_referencia": m.documento_referencia,
        "usuario": usuario,
        "id_venta": m.id_venta,
        "fecha": m.fecha,
    }


# --- Carga Excel -------------------------------------------------------------------------


@router.get(
    "/cargas/plantilla", summary="Plantilla Excel: SKU, Nombre Producto, Cantidad, Precio Normal, Precio Evento"
)
def plantilla_carga():
    return Response(
        cargas.plantilla(),
        media_type=XLSX,
        headers={"Content-Disposition": 'attachment; filename="plantilla_carga_sucursal.xlsx"'},
    )


@router.post(
    "/sucursales/{id_sucursal}/cargas/previsualizar",
    response_model=ResultadoCarga,
    summary="Revisa el archivo sin guardar cambios",
)
async def previsualizar_carga(id_sucursal: int, db: DB, archivo: UploadFile = File(...)):
    return cargas.previsualizar(db, id_sucursal, await _leer(archivo), archivo.filename or "")


@router.post(
    "/sucursales/{id_sucursal}/cargas/confirmar",
    response_model=ResultadoCarga,
    summary="Aplica stock y precios (todo o nada)",
)
async def confirmar_carga(
    id_sucursal: int,
    db: DB,
    admin: Admin,
    archivo: UploadFile = File(...),
    documento_referencia: str | None = Form(None, max_length=100),
):
    return cargas.confirmar(
        db, id_sucursal, await _leer(archivo), archivo.filename or "", documento_referencia, admin.id_usuario
    )
