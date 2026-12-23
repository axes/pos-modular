import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import models  # noqa: F401  (registra las tablas)
from app.config import settings
from app.db import SessionLocal, engine
from app.errors import ErrorDominio
from app.migraciones import actualizar
from app.models import Perfil, Usuario
from app.routers import admin_catalogo, admin_org, admin_ventas, auth, caja, estado, health, productos
from app.seed import seed
from app.services import documentos
from app.services.catalogo import media_dir
from app.worker import cola

BACKEND_DIR = Path(__file__).resolve().parent.parent
log = logging.getLogger("pos")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # El esquema se actualiza con las migraciones pendientes (Alembic) en cada inicio.
    actualizar(engine)
    with SessionLocal() as db:
        if settings.seed_on_startup:
            seed(db)
        if not db.scalar(select(Usuario.id_usuario).where(Usuario.perfil == Perfil.administrador).limit(1)):
            log.warning("No hay administradores. Ejecute `python -m app init` (o `python -m app init --demo`).")
    with SessionLocal() as db:
        if liberados := documentos.liberar_en_proceso(db):
            log.warning("Se liberaron %s envíos que quedaron a medias al detenerse el servidor.", liberados)
    cola.iniciar()
    yield
    cola.detener()


app = FastAPI(
    title=settings.app_name,
    version="0.4.0",
    description="Backend del MVP de POS Modular (PEP801). Integraciones externas simuladas.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ErrorDominio)
async def _error_dominio(_: Request, exc: ErrorDominio):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detalle})


app.include_router(health.router)
app.include_router(productos.router)
app.include_router(auth.router)
app.include_router(caja.router)
app.include_router(estado.router)
app.include_router(admin_org.router)
app.include_router(admin_catalogo.router)
app.include_router(admin_ventas.router)
app.mount("/media", StaticFiles(directory=media_dir()), name="media")


def resolver_frontend(ruta: str) -> Path | None:
    d = Path(ruta)
    if not d.is_absolute():
        d = (BACKEND_DIR / d).resolve()
    return d if (d / "index.html").is_file() else None


class SPAStaticFiles(StaticFiles):
    """Archivos estáticos con respaldo a index.html para rutas de la interfaz (p. ej. /admin)."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404 or path.startswith(("api/", "media/")) or "." in path.rsplit("/", 1)[-1]:
                raise
            return await super().get_response("index.html", scope)


def montar_frontend(aplicacion: FastAPI, directorio: Path) -> None:
    """Publica la interfaz compilada en "/". Se monta al final: las rutas /api, /docs y /health tienen prioridad."""
    aplicacion.mount("/", SPAStaticFiles(directory=directorio, html=True), name="frontend")


# El mismo servidor publica la interfaz: cada terminal de la red abre http://IP-DEL-SERVIDOR:8000
if (dist := resolver_frontend(settings.frontend_dist)) is not None:
    montar_frontend(app, dist)
