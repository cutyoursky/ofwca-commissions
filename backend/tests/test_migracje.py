from pathlib import Path

import app.tables  # noqa: F401 - rejestruje tabele w Base.metadata
import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from app.db import Base, make_engine
from sqlalchemy import inspect

ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"


@pytest.fixture
def alembic_cfg(tmp_path):
    """Konfiguracja Alembica wskazujaca na pusta baze w pliku tymczasowym."""
    url = f"sqlite:///{(tmp_path / 'migracje.db').as_posix()}"
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg, url


def test_migracje_daja_schemat_jak_tables(alembic_cfg):
    cfg, url = alembic_cfg
    command.upgrade(cfg, "head")

    engine = make_engine(url)
    with engine.connect() as polaczenie:
        roznice = compare_metadata(MigrationContext.configure(polaczenie), Base.metadata)
    engine.dispose()
    # pusta lista = nikt nie zmienil tables.py bez dopisania migracji
    assert roznice == []


def test_migracje_tworza_wszystkie_tabele(alembic_cfg):
    cfg, url = alembic_cfg
    command.upgrade(cfg, "head")

    engine = make_engine(url)
    tabele = set(inspect(engine).get_table_names())
    engine.dispose()
    assert tabele == set(Base.metadata.tables) | {"alembic_version"}


def test_migracje_downgrade_do_zera(alembic_cfg):
    cfg, url = alembic_cfg
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")

    engine = make_engine(url)
    tabele = set(inspect(engine).get_table_names())
    engine.dispose()
    assert tabele == {"alembic_version"}
