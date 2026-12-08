from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registra las tablas)
from app.config import settings
from app.db import Base, SessionLocal, engine
from app.routers import health, productos
from app.seed import seed


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Desarrollo: crea tablas y carga datos de demostración.
    # Las migraciones (Alembic) llegan en un incremento posterior.
    Base.metadata.create_all(engine)
    if settings.seed_on_startup:
        with SessionLocal() as db:
            seed(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Backend del MVP de POS Modular (proyecto académico PEP801). Integraciones externas simuladas.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(productos.router)
