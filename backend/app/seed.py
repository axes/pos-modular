"""Datos de demostración: los mismos 16 productos ficticios del prototipo frontend."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Categoria, Disponibilidad, Perfil, Producto, Usuario

CATEGORIAS = [
    ("estrategia", "Estrategia"),
    ("familiares", "Familiares"),
    ("cartas", "Cartas"),
    ("infantil", "Infantil"),
    ("accesorios", "Accesorios"),
]

# (id, sku, nombre, categoría, precio CLP, disponibilidad, imagen_ref)
PRODUCTOS = [
    ("P01", "JM-1001", "Aventureros del Valle", "estrategia", 34990, "disponible", "Castle"),
    ("P02", "JM-1002", "Ruta de Mercaderes", "estrategia", 29990, "disponible", "Map"),
    ("P03", "JM-1003", "Torres de Bruma", "estrategia", 44990, "disponible", "Shield"),
    ("P04", "JM-1004", "Colonia Orbital", "estrategia", 39990, "pocas", "Rocket"),
    ("P05", "JM-2001", "Carrera de Tortugas", "familiares", 19990, "disponible", "Flag"),
    ("P06", "JM-2002", "Picnic de Monstruos", "familiares", 24990, "disponible", "Ghost"),
    ("P07", "JM-2003", "Laberinto Mágico", "familiares", 27990, "pocas", "Sparkles"),
    ("P08", "JM-3001", "Duelo de Cartas Quimera", "cartas", 12990, "disponible", "Layers"),
    ("P09", "JM-3002", "Reino de Naipes", "cartas", 8990, "agotado", "Crown"),
    ("P10", "JM-4001", "Mi Primer Memorice", "infantil", 11990, "disponible", "Shapes"),
    ("P11", "JM-4002", "Bloques Animales", "infantil", 15990, "disponible", "Blocks"),
    ("P12", "JM-4003", "Puzzle Bosque 60 piezas", "infantil", 13990, "disponible", "Puzzle"),
    ("P13", "JM-5001", "Fundas para cartas (100 u.)", "accesorios", 3990, "disponible", "Archive"),
    ("P14", "JM-5002", "Set de dados poliédricos", "accesorios", 6990, "disponible", "Dices"),
    ("P15", "JM-5003", "Tapete de juego 60×60", "accesorios", 14990, "pocas", "Square"),
    ("P16", "JM-5004", "Organizador de fichas", "accesorios", 9990, "disponible", "Box"),
]

# Usuarios de demostración sin contraseña; las credenciales se definen en el incremento de autenticación.
USUARIOS = [
    ("cajero1", "Cajero Demo", Perfil.cajero),
    ("admin", "Administrador Demo", Perfil.administrador),
    ("totem1", "Tótem 1", Perfil.totem),
]


def seed(db: Session) -> bool:
    """Carga los datos si la base está vacía. Devuelve True si cargó algo."""
    if db.scalar(select(Producto.id_producto).limit(1)):
        return False
    for orden, (cid, nombre) in enumerate(CATEGORIAS):
        db.add(Categoria(id_categoria=cid, nombre=nombre, orden=orden))
    for pid, sku, nombre, cat, precio, disp, img in PRODUCTOS:
        db.add(
            Producto(
                id_producto=pid,
                sku=sku,
                nombre=nombre,
                id_categoria=cat,
                precio=precio,
                disponibilidad=Disponibilidad(disp),
                imagen_ref=img,
            )
        )
    for username, nombre, perfil in USUARIOS:
        db.add(Usuario(username=username, nombre=nombre, perfil=perfil))
    db.commit()
    return True
