"""Alembic: skad wziac baze i jak wyglada docelowy schemat (app.tables)."""

import os
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv

import app.tables  # noqa: F401 - rejestruje tabele w Base.metadata
from app.db import Base, make_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _url() -> str:
    """Adres z konfiguracji (testy), inaczej DATABASE_URL z .env."""
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    load_dotenv()
    return os.environ["DATABASE_URL"]


def run_migrations_offline() -> None:
    """Tryb --sql: wypisuje SQL zamiast laczyc sie z baza."""
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # make_engine: ten sam silnik co aplikacja (PRAGMA foreign_keys=ON)
    engine = make_engine(_url())
    with engine.connect() as connection:
        # SQLite nie umie wiekszosci ALTER TABLE: batch = kopia tabeli ze zmiana
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
