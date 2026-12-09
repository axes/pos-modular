"""Datos de demostración. Solo se cargan si la base no tiene productos."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Categoria,
    MovimientoStock,
    Perfil,
    Producto,
    ProductoSucursal,
    Sucursal,
    Terminal,
    TipoMovimiento,
    TipoSucursal,
    TipoTerminal,
    Usuario,
)
from app.security import hash_secreto

CATEGORIAS = [
    ("estrategia", "Estrategia"),
    ("familiares", "Familiares"),
    ("cartas", "Cartas"),
    ("infantil", "Infantil"),
    ("accesorios", "Accesorios"),
]

# (id, sku, nombre, categoría, precio CLP, stock inicial en la sucursal demo, imagen_ref)
# Códigos de barras ficticios: 7800000000 + número de producto.
PRECIOS_EVENTO_DEMO = {"P01": 29990, "P06": 21990}
PRODUCTOS = [
    ("P01", "JM-1001", "Aventureros del Valle", "estrategia", 34990, 20, "Castle"),
    ("P02", "JM-1002", "Ruta de Mercaderes", "estrategia", 29990, 20, "Map"),
    ("P03", "JM-1003", "Torres de Bruma", "estrategia", 44990, 20, "Shield"),
    ("P04", "JM-1004", "Colonia Orbital", "estrategia", 39990, 3, "Rocket"),
    ("P05", "JM-2001", "Carrera de Tortugas", "familiares", 19990, 20, "Flag"),
    ("P06", "JM-2002", "Picnic de Monstruos", "familiares", 24990, 20, "Ghost"),
    ("P07", "JM-2003", "Laberinto Mágico", "familiares", 27990, 3, "Sparkles"),
    ("P08", "JM-3001", "Duelo de Cartas Quimera", "cartas", 12990, 20, "Layers"),
    ("P09", "JM-3002", "Reino de Naipes", "cartas", 8990, 0, "Crown"),
    ("P10", "JM-4001", "Mi Primer Memorice", "infantil", 11990, 20, "Shapes"),
    ("P11", "JM-4002", "Bloques Animales", "infantil", 15990, 20, "Blocks"),
    ("P12", "JM-4003", "Puzzle Bosque 60 piezas", "infantil", 13990, 20, "Puzzle"),
    ("P13", "JM-5001", "Fundas para cartas (100 u.)", "accesorios", 3990, 50, "Archive"),
    ("P14", "JM-5002", "Set de dados poliédricos", "accesorios", 6990, 30, "Dices"),
    ("P15", "JM-5003", "Tapete de juego 60×60", "accesorios", 14990, 3, "Square"),
    ("P16", "JM-5004", "Organizador de fichas", "accesorios", 9990, 20, "Box"),
]

SUCURSAL_DEMO = "Tienda Demo"
TERMINALES_DEMO = [("Caja 1", TipoTerminal.caja), ("Caja 2", TipoTerminal.caja), ("Tótem 1", TipoTerminal.totem)]

# Credenciales de demostración (documentadas en el README). No usar en producción.
CAJEROS_DEMO = [("cajero1", "Cajero Demo 1", "1234"), ("cajero2", "Cajero Demo 2", "5678")]


def seed(db: Session) -> bool:
    """Carga los datos si la base está vacía. Devuelve True si cargó algo."""
    if db.scalar(select(Producto.id_producto).limit(1)):
        return False
    for orden, (cid, nombre) in enumerate(CATEGORIAS):
        db.add(Categoria(id_categoria=cid, nombre=nombre, orden=orden))
    for pid, sku, nombre, cat, precio, _, img in PRODUCTOS:
        db.add(
            Producto(
                id_producto=pid,
                sku=sku,
                nombre=nombre,
                id_categoria=cat,
                precio=precio,
                imagen_ref=img,
                codigo_barras=f"7800000000{int(pid[1:]):03d}",
            )
        )

    admin = Usuario(
        username="admin",
        nombre="Administrador Demo",
        perfil=Perfil.administrador,
        password_hash=hash_secreto(settings.admin_password),
    )
    db.add(admin)
    for username, nombre, pin in CAJEROS_DEMO:
        db.add(Usuario(username=username, nombre=nombre, perfil=Perfil.cajero, pin_hash=hash_secreto(pin)))

    sucursal = Sucursal(nombre=SUCURSAL_DEMO, tipo=TipoSucursal.tienda, permitir_venta_sin_stock=False)
    db.add(sucursal)
    db.flush()
    for nombre, tipo in TERMINALES_DEMO:
        db.add(Terminal(id_sucursal=sucursal.id_sucursal, nombre=nombre, tipo=tipo))
    for pid, *_, stock, _ in PRODUCTOS:
        db.add(
            ProductoSucursal(
                id_sucursal=sucursal.id_sucursal,
                id_producto=pid,
                stock=stock,
                precio_evento=PRECIOS_EVENTO_DEMO.get(pid),
            )
        )
        if stock:
            db.add(
                MovimientoStock(
                    id_sucursal=sucursal.id_sucursal,
                    id_producto=pid,
                    tipo=TipoMovimiento.asignacion_inicial,
                    cantidad=stock,
                    saldo=stock,
                    observacion="Carga inicial de demostración",
                    id_usuario=admin.id_usuario,
                )
            )
    db.commit()
    return True
