"""Comandos del POS.

    python -m app              inicia el servidor en la red local
    python -m app init         prepara una instalación nueva (base de datos y primer administrador)
    python -m app init --demo  igual, pero con los datos de demostración
    python -m app migrar       actualiza el esquema de la base de datos
    python -m app respaldo     copia la base de datos y las imágenes a un .zip
"""

import argparse
import getpass
import shutil
import socket
import sqlite3
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from app.config import settings

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _ip_local() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def servidor(_args) -> int:
    import uvicorn

    print(f"POS Modular — este PC:          http://localhost:{settings.port}")
    print(f"POS Modular — otros terminales: http://{_ip_local()}:{settings.port}")
    uvicorn.run("app.main:app", host=settings.host, port=settings.port)
    return 0


def migrar(_args) -> int:
    from app.db import engine
    from app.migraciones import actualizar

    antes, despues = actualizar(engine)
    if antes == despues:
        print(f"Esquema al día ({despues}).")
    else:
        print(f"Esquema actualizado: {antes or 'vacío'} → {despues}")
    return 0


def _pedir_password() -> str:
    while True:
        p1 = getpass.getpass("Contraseña del administrador (mínimo 8 caracteres): ")
        if len(p1) < 8:
            print("Debe tener al menos 8 caracteres.")
            continue
        if getpass.getpass("Repita la contraseña: ") != p1:
            print("Las contraseñas no coinciden.")
            continue
        return p1


def init(args) -> int:
    from sqlalchemy import select

    from app.db import SessionLocal, engine
    from app.migraciones import actualizar
    from app.models import Perfil, Usuario
    from app.security import hash_secreto
    from app.seed import seed

    env = Path(".env")  # la configuración se lee desde la carpeta donde se ejecuta el comando
    if not env.exists() and (BACKEND_DIR / ".env.example").exists():
        shutil.copy(BACKEND_DIR / ".env.example", env)
        print(f"Se creó {env.resolve()} a partir de .env.example: revise los datos del emisor y las integraciones.")

    actualizar(engine)
    print("Base de datos lista.")

    with SessionLocal() as db:
        if args.demo:
            cargado = seed(db)
            print("Datos de demostración cargados." if cargado else "La base ya tenía datos: no se cargó la demo.")
            return 0
        existente = db.scalar(select(Usuario).where(Usuario.perfil == Perfil.administrador).limit(1))
        if existente:
            print(f"Ya existe el administrador «{existente.username}». Cree otros usuarios desde /admin → Usuarios.")
            return 0
        interactivo = args.password is None  # con --password no se pregunta nada (instalación por script)
        usuario = args.usuario or (interactivo and input("Usuario administrador [admin]: ").strip()) or "admin"
        usuario = usuario.lower()
        nombre = args.nombre or (interactivo and input("Nombre visible [Administrador]: ").strip()) or "Administrador"
        password = _pedir_password() if interactivo else args.password
        if len(password) < 8:
            print("La contraseña debe tener al menos 8 caracteres.", file=sys.stderr)
            return 2
        admin = Usuario(username=usuario, nombre=nombre, perfil=Perfil.administrador)
        admin.password_hash = hash_secreto(password)
        db.add(admin)
        db.commit()
    print(f"Administrador «{usuario}» creado. Inicie el servidor con: python -m app")
    print("Luego, en /admin: cree la sucursal, sus cajas, los cajeros y cargue el Excel de stock.")
    return 0


def _ruta_sqlite() -> Path | None:
    url = settings.database_url
    if not url.startswith("sqlite:///") or url in ("sqlite:///", "sqlite:///:memory:"):
        return None
    ruta = Path(url.removeprefix("sqlite:///"))
    return ruta.resolve()  # relativa a la carpeta de ejecución, igual que SQLAlchemy


def respaldo(args) -> int:
    from app.services.catalogo import media_dir

    origen = _ruta_sqlite()
    if origen is None or not origen.exists():
        print("El respaldo automático solo está disponible para bases SQLite existentes.", file=sys.stderr)
        return 2
    destino_dir = Path(args.destino or BACKEND_DIR / "respaldos")
    destino_dir.mkdir(parents=True, exist_ok=True)
    archivo = destino_dir / f"respaldo-pos-{datetime.now():%Y%m%d-%H%M%S}.zip"
    media = media_dir()
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "pos.db"
        # La API de respaldo de SQLite copia una foto consistente aunque el servidor esté vendiendo.
        with sqlite3.connect(origen) as src, sqlite3.connect(copia) as dst:
            src.backup(dst)
        with zipfile.ZipFile(archivo, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(copia, "pos.db")
            if media.is_dir():
                for f in media.rglob("*"):
                    if f.is_file():
                        z.write(f, Path("media") / f.relative_to(media))
    print(f"Respaldo creado: {archivo}")
    print("Para restaurar: detenga el servidor, reemplace la base por pos.db y la carpeta media por la del .zip.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m app", description="POS Modular")
    sub = p.add_subparsers(dest="comando")
    sub.add_parser("servidor", help="inicia el servidor (comando por defecto)")
    i = sub.add_parser("init", help="prepara una instalación nueva")
    i.add_argument("--demo", action="store_true", help="carga sucursal, productos y usuarios de demostración")
    i.add_argument("--usuario", help="usuario del primer administrador")
    i.add_argument("--nombre", help="nombre visible del administrador")
    i.add_argument("--password", help="contraseña (si se omite, se pide sin mostrarla)")
    sub.add_parser("migrar", help="actualiza el esquema de la base de datos")
    r = sub.add_parser("respaldo", help="copia la base de datos y las imágenes a un .zip")
    r.add_argument("--destino", help="carpeta de destino (por defecto backend/respaldos)")
    args = p.parse_args(argv)
    acciones = {None: servidor, "servidor": servidor, "init": init, "migrar": migrar, "respaldo": respaldo}
    return acciones[args.comando](args)


if __name__ == "__main__":
    sys.exit(main())
