"""Entorno de Alembic. La URL sale de la configuración del POS (POS_DATABASE_URL o .env)."""

from alembic import context
from sqlalchemy import pool

from app import models  # noqa: F401  (registra las tablas)
from app.config import settings
from app.db import Base, make_engine

config = context.config
target_metadata = Base.metadata


def _url() -> str:
    return config.attributes.get("url") or config.get_main_option("sqlalchemy.url") or settings.database_url


def run_migrations_offline() -> None:
    context.configure(url=_url(), target_metadata=target_metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    conexion = config.attributes.get("connection")
    if conexion is not None:
        _ejecutar(conexion)
        return
    engine = make_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as conexion:
        _ejecutar(conexion)
    engine.dispose()


def _ejecutar(conexion) -> None:
    # render_as_batch: SQLite no admite ALTER de columnas; Alembic recrea la tabla.
    context.configure(connection=conexion, target_metadata=target_metadata, render_as_batch=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
