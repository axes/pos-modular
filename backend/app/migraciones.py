"""Esquema de la base de datos con Alembic: se actualiza solo al iniciar y con `python -m app migrar`."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

BACKEND_DIR = Path(__file__).resolve().parent.parent
REVISION_INICIAL = "0001"


def _config(conexion=None) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    if conexion is not None:
        cfg.attributes["connection"] = conexion
    return cfg


def revision_actual(engine) -> str | None:
    with engine.connect() as c:
        return MigrationContext.configure(c).get_current_revision()


def revision_final() -> str:
    return ScriptDirectory.from_config(_config()).get_current_head()


def actualizar(engine) -> tuple[str | None, str]:
    """Lleva la base a la última revisión. Devuelve (revisión anterior, revisión final).

    Una base creada antes de las migraciones (con create_all) ya tiene el esquema inicial: se marca
    como 0001 sin recrear tablas y luego se aplican las revisiones siguientes.
    """
    antes = revision_actual(engine)
    with engine.begin() as conexion:
        cfg = _config(conexion)
        if antes is None and "productos" in inspect(conexion).get_table_names():
            command.stamp(cfg, REVISION_INICIAL)
        command.upgrade(cfg, "head")
    return antes, revision_actual(engine)
