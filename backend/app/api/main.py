"""Aplikacja FastAPI. Uruchomienie (z folderu backend):
    uvicorn app.api.main:create_app --factory --reload
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

import app.tables  # noqa: F401 - rejestruje tabele w Base.metadata
from app.api import do_wyjasnienia, importy, podsumowanie, slowniki
from app.api.deps import SessionDep
from app.db import make_engine
from app.services.zatwierdzanie import OkresZatwierdzony


def create_app(database_url: str | None = None) -> FastAPI:
    """Fabryka aplikacji: testy podaja wlasna baze, normalnie DATABASE_URL z .env."""
    if database_url is None:
        load_dotenv()
        database_url = os.environ["DATABASE_URL"]

    aplikacja = FastAPI(title="OFWCA Commissions", version="0.6")
    aplikacja.state.engine = make_engine(database_url)

    @aplikacja.exception_handler(OkresZatwierdzony)
    def okres_zatwierdzony(_: Request, blad: OkresZatwierdzony) -> JSONResponse:
        """Zmiana w zatwierdzonym okresie (import, usuniecie importu / stawki) -> 409."""
        return JSONResponse({"detail": str(blad)}, status_code=status.HTTP_409_CONFLICT)

    @aplikacja.exception_handler(RequestValidationError)
    def bledne_dane(_: Request, blad: RequestValidationError) -> JSONResponse:
        """Bledy walidacji FastAPI jako {detail: tekst} - jak kazdy blad API (docs/models.ts)."""
        opisy = []
        for e in blad.errors():
            pole = ".".join(str(x) for x in e["loc"][1:]) or str(e["loc"][0])  # bez 'body'
            opisy.append(f"{pole}: {e['msg']}")
        return JSONResponse(
            {"detail": "Nieprawidłowe dane – " + "; ".join(opisy)},
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    @aplikacja.get("/api/health")
    def health(session: SessionDep) -> dict[str, str]:
        session.execute(text("SELECT 1"))
        return {"status": "ok", "baza": "ok"}

    aplikacja.include_router(slowniki.router)
    aplikacja.include_router(importy.router)
    aplikacja.include_router(podsumowanie.router)
    aplikacja.include_router(do_wyjasnienia.router)
    return aplikacja
