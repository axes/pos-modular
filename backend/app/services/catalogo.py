"""Administración del catálogo maestro: productos, categorías, imágenes e importación desde Excel."""

import re
import secrets
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.models import Categoria, Producto
from app.services import planillas

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
TIPOS_IMAGEN = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_IMAGEN = 3 * 1024 * 1024


def media_dir() -> Path:
    d = Path(settings.media_dir)
    if not d.is_absolute():
        d = BACKEND_DIR / d
    d.mkdir(parents=True, exist_ok=True)
    return d


def _slug(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")
    return s[:30] or "categoria"


# --- Categorías ----------------------------------------------------------------


def crear_categoria(db: Session, nombre: str, id_categoria: str | None = None, orden: int = 0) -> Categoria:
    c = Categoria(id_categoria=id_categoria or _slug(nombre), nombre=nombre.strip(), orden=orden)
    db.add(c)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("Ya existe una categoría con ese identificador") from exc
    return c


def actualizar_categoria(db: Session, id_categoria: str, cambios: dict) -> Categoria:
    c = db.get(Categoria, id_categoria)
    if not c:
        raise NoEncontrado("Categoría no encontrada")
    for k, v in cambios.items():
        setattr(c, k, v)
    db.commit()
    return c


# --- Productos -------------------------------------------------------------------


def _siguiente_id(db: Session) -> str:
    n = db.scalar(select(func.count()).select_from(Producto)) or 0
    while True:
        n += 1
        pid = f"P{n:05d}"
        if not db.get(Producto, pid):
            return pid


def _validar_categoria(db: Session, id_categoria: str | None) -> None:
    if id_categoria and not db.get(Categoria, id_categoria):
        raise NoEncontrado(f"Categoría '{id_categoria}' no existe")


def crear_producto(db: Session, datos: dict) -> Producto:
    _validar_categoria(db, datos.get("id_categoria"))
    datos = {**datos, "sku": datos["sku"].strip().upper()}
    if datos.get("codigo_barras"):
        datos["codigo_barras"] = datos["codigo_barras"].strip()
    p = Producto(id_producto=_siguiente_id(db), **datos)
    db.add(p)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("El SKU o el código de barras ya existe") from exc
    return p


def obtener_producto(db: Session, id_producto: str) -> Producto:
    p = db.get(Producto, id_producto)
    if not p:
        raise NoEncontrado("Producto no encontrado")
    return p


def actualizar_producto(db: Session, id_producto: str, cambios: dict) -> Producto:
    p = obtener_producto(db, id_producto)
    if "id_categoria" in cambios:
        _validar_categoria(db, cambios["id_categoria"])
    if cambios.get("sku"):
        cambios["sku"] = cambios["sku"].strip().upper()
    for k, v in cambios.items():
        setattr(p, k, v)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictoRegla("El SKU o el código de barras ya existe") from exc
    return p


def guardar_imagen(db: Session, id_producto: str, contenido: bytes, content_type: str) -> Producto:
    p = obtener_producto(db, id_producto)
    ext = TIPOS_IMAGEN.get(content_type)
    if not ext:
        raise DatoInvalido("Formato de imagen no permitido (use JPG, PNG o WEBP)")
    if len(contenido) > MAX_IMAGEN:
        raise DatoInvalido("La imagen supera 3 MB")
    firma = {".jpg": b"\xff\xd8", ".png": b"\x89PNG", ".webp": b"RIFF"}[ext]
    if not contenido.startswith(firma):
        raise DatoInvalido("El archivo no corresponde a una imagen válida")
    nombre = f"{p.id_producto}-{secrets.token_hex(4)}{ext}"
    (media_dir() / nombre).write_bytes(contenido)
    anterior = p.imagen_archivo
    p.imagen_archivo = nombre
    db.commit()
    if anterior:
        (media_dir() / anterior).unlink(missing_ok=True)
    return p


# --- Importación del maestro ----------------------------------------------------------

COLUMNAS_MAESTRO = {
    "sku": ["sku", "codigo", "código", "cod_prod"],
    "nombre": ["nombre", "nombre producto", "descripcion", "descripción"],
    "categoria": ["categoria", "categoría"],
    "codigo_barras": ["codigo de barras", "código de barras", "barcode", "ean"],
    "precio": ["precio", "precio normal"],
}


def importar_maestro(db: Session, contenido: bytes, nombre_archivo: str, confirmar: bool) -> dict:
    """Crea o actualiza productos por SKU. Columnas: SKU, Nombre, Categoría, Código de barras, Precio."""
    filas = planillas.leer(contenido, nombre_archivo, COLUMNAS_MAESTRO, requeridas=["sku", "nombre"])
    resultado = []
    categorias = {c.id_categoria: c for c in db.scalars(select(Categoria))}
    por_nombre = {c.nombre.lower(): c for c in categorias.values()}
    vistos: set[str] = set()
    for f in filas:
        errores, avisos = [], []
        sku = (f.get("sku") or "").strip().upper()
        nombre = (f.get("nombre") or "").strip()
        if not sku:
            errores.append("SKU vacío")
        if sku in vistos:
            errores.append("SKU repetido en el archivo")
        vistos.add(sku)
        if not nombre:
            errores.append("Nombre vacío")
        precio = planillas.entero(f.get("precio"), errores, "Precio", requerido=False)
        cat_txt = (f.get("categoria") or "").strip()
        cat = categorias.get(cat_txt) or por_nombre.get(cat_txt.lower()) if cat_txt else None
        if cat_txt and not cat:
            avisos.append(f"Categoría '{cat_txt}' se creará")
        existente = db.scalar(select(Producto).where(func.upper(Producto.sku) == sku)) if sku else None
        resultado.append(
            {
                "fila": f["_fila"],
                "sku": sku,
                "nombre": nombre,
                "accion": "actualizar" if existente else "crear",
                "errores": errores,
                "avisos": avisos,
                "_datos": (existente, nombre, cat_txt, cat, (f.get("codigo_barras") or "").strip() or None, precio),
            }
        )
    hay_errores = any(r["errores"] for r in resultado)
    if confirmar and not hay_errores:
        try:
            for r in resultado:
                existente, nombre, cat_txt, cat, barras, precio = r["_datos"]
                if cat_txt and not cat:
                    cat = Categoria(id_categoria=_slug(cat_txt), nombre=cat_txt)
                    db.add(cat)
                    db.flush()
                    categorias[cat.id_categoria] = cat
                    por_nombre[cat.nombre.lower()] = cat
                if existente:
                    existente.nombre = nombre
                    if cat:
                        existente.id_categoria = cat.id_categoria
                    if barras:
                        existente.codigo_barras = barras
                    if precio is not None:
                        existente.precio = precio
                else:
                    db.add(
                        Producto(
                            id_producto=_siguiente_id(db),
                            sku=r["sku"],
                            nombre=nombre,
                            id_categoria=cat.id_categoria if cat else None,
                            codigo_barras=barras,
                            precio=precio or 0,
                        )
                    )
                    db.flush()
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise ConflictoRegla("Código de barras duplicado con otro producto") from exc
    for r in resultado:
        r.pop("_datos")
    return {
        "filas": len(resultado),
        "crear": sum(r["accion"] == "crear" for r in resultado),
        "actualizar": sum(r["accion"] == "actualizar" for r in resultado),
        "con_errores": sum(bool(r["errores"]) for r in resultado),
        "aplicado": confirmar and not hay_errores,
        "detalle": resultado,
    }
