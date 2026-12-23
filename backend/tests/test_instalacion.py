"""Instalación limpia: migraciones, comando init y respaldo."""

import zipfile

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect, select
from sqlalchemy.orm import sessionmaker

import app.__main__ as cli
import app.db as db_mod
from app.config import settings
from app.db import Base, make_engine
from app.migraciones import REVISION_INICIAL, _config, actualizar, revision_actual, revision_final
from app.models import Perfil, Producto, Usuario
from app.security import verificar_secreto


@pytest.fixture
def base_archivo(tmp_path, monkeypatch):
    """Base SQLite en archivo, usada por los comandos como en una instalación real."""
    url = f"sqlite:///{tmp_path / 'pos.db'}"
    engine = make_engine(url)
    monkeypatch.setattr(settings, "database_url", url)
    monkeypatch.setattr(db_mod, "engine", engine)
    monkeypatch.setattr(db_mod, "SessionLocal", sessionmaker(bind=engine, autoflush=False, expire_on_commit=False))
    monkeypatch.chdir(tmp_path)
    yield engine
    engine.dispose()


def test_migraciones_crean_el_esquema_de_los_modelos(base_archivo):
    antes, despues = actualizar(base_archivo)
    assert antes is None and despues == revision_final()
    with base_archivo.connect() as c:
        diferencias = compare_metadata(MigrationContext.configure(c, opts={"compare_type": True}), Base.metadata)
    assert diferencias == [], "Falta una migración: ejecute `alembic revision --autogenerate`"


def test_base_creada_antes_de_las_migraciones_se_marca_sin_perder_datos(base_archivo):
    # Instalación anterior a Alembic: el esquema de la revisión 0001 sin la tabla alembic_version.
    with base_archivo.begin() as c:
        cfg = _config(c)
        command.upgrade(cfg, REVISION_INICIAL)
        c.exec_driver_sql("DROP TABLE alembic_version")
    assert revision_actual(base_archivo) is None
    with sessionmaker(bind=base_archivo)() as s:
        s.add(Producto(id_producto="X1", sku="SKU-1", nombre="Previo", precio=1000))
        s.commit()
    actualizar(base_archivo)
    assert revision_actual(base_archivo) == revision_final()
    with sessionmaker(bind=base_archivo)() as s:
        assert s.scalar(select(Producto.nombre)) == "Previo"


def test_init_crea_admin_sin_datos_demo_y_no_lo_duplica(base_archivo, capsys):
    assert cli.main(["init", "--usuario", "Jefa", "--nombre", "Jefa de tienda", "--password", "clave-segura-1"]) == 0
    with db_mod.SessionLocal() as s:
        admins = s.scalars(select(Usuario).where(Usuario.perfil == Perfil.administrador)).all()
        assert [a.username for a in admins] == ["jefa"]
        assert verificar_secreto("clave-segura-1", admins[0].password_hash)
        assert s.scalar(select(Producto.id_producto)) is None  # instalación limpia
    assert (base_archivo.url.database and inspect(base_archivo).has_table("alembic_version"))
    assert cli.main(["init", "--usuario", "otro", "--password", "clave-segura-2"]) == 0
    assert "Ya existe el administrador «jefa»" in capsys.readouterr().out


def test_init_rechaza_clave_corta(base_archivo):
    assert cli.main(["init", "--usuario", "admin", "--password", "corta"]) == 2


def test_init_demo_carga_datos(base_archivo):
    assert cli.main(["init", "--demo"]) == 0
    with db_mod.SessionLocal() as s:
        assert s.scalar(select(Usuario.username).where(Usuario.username == "cajero1")) == "cajero1"


def test_respaldo_genera_zip_con_base_e_imagenes(base_archivo, tmp_path, monkeypatch):
    cli.main(["init", "--demo"])
    media = tmp_path / "media"
    (media / "productos").mkdir(parents=True)
    (media / "productos" / "p.png").write_bytes(b"\x89PNG")
    monkeypatch.setattr(settings, "media_dir", str(media))
    assert cli.main(["respaldo", "--destino", str(tmp_path / "resp")]) == 0
    [zip_] = list((tmp_path / "resp").glob("respaldo-pos-*.zip"))
    with zipfile.ZipFile(zip_) as z:
        assert set(z.namelist()) == {"pos.db", "media/productos/p.png"}
        z.extract("pos.db", tmp_path / "rest")
    restaurada = make_engine(f"sqlite:///{tmp_path / 'rest' / 'pos.db'}")
    with sessionmaker(bind=restaurada)() as s:
        assert s.scalar(select(Usuario.username).where(Usuario.username == "cajero1"))
    restaurada.dispose()
