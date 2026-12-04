"""Aplikacja FastAPI. Uruchomienie (z folderu backend):
    uvicorn app.api.main:create_app --factory --reload
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from sqlalchemy import text

import app.tables  # noqa: F401 - rejestruje tabele w Base.metadata
from app.api import do_wyjasnienia, importy, podsumowanie, slowniki
from app.api.deps import SessionDep
from app.db import make_engine


def create_app(database_url: str | None = None) -> FastAPI:
    """Fabryka aplikacji: testy podaja wlasna baze, normalnie DATABASE_URL z .env."""
    if database_url is None:
        load_dotenv()
        database_url = os.environ["DATABASE_URL"]

    aplikacja = FastAPI(title="OFWCA Commissions", version="0.4")
    aplikacja.state.engine = make_engine(database_url)

    @aplikacja.get("/api/health")
    def health(session: SessionDep) -> dict[str, str]:
        session.execute(text("SELECT 1"))
        return {"status": "ok", "baza": "ok"}

    aplikacja.include_router(slowniki.router)
    aplikacja.include_router(importy.router)
    aplikacja.include_router(podsumowanie.router)
    aplikacja.include_router(do_wyjasnienia.router)
    return aplikacja
