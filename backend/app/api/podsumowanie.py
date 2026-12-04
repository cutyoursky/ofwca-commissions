"""Podsumowanie miesiaca: ekran 'Rozliczenie miesiaca'."""

from datetime import date

from fastapi import APIRouter, HTTPException, status

from app.api.deps import SessionDep
from app.api.schemas import PodsumowanieMiesiacaOut, RozliczenieOut
from app.services.podsumowanie import podsumowanie_okresu

router = APIRouter(prefix="/api/podsumowanie")


def _okres(tekst: str) -> date:
    """'2026-08' -> 2026-08-01; zly format albo miesiac -> 422."""
    try:
        return date.fromisoformat(f"{tekst}-01")
    except ValueError:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Okres '{tekst}' – oczekiwany format RRRR-MM, np. 2026-08",
        ) from None


@router.get("/{okres}")
def podsumowanie_miesiaca(session: SessionDep, okres: str) -> PodsumowanieMiesiacaOut:
    miesiac = _okres(okres)
    try:
        wynik = podsumowanie_okresu(session, miesiac)
    except ValueError as blad:
        # brak stawki / daty / dwie stawki: rozliczenie nie zgaduje
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(blad)) from blad
    if wynik is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Brak importów za {miesiac:%m/%Y}")

    return PodsumowanieMiesiacaOut(
        okres=wynik.okres,
        prowizja_tu=wynik.prowizja_tu,
        wyplaty_ofwca=wynik.wyplaty_ofwca,
        marza=wynik.marza,
        rozliczenia=[
            RozliczenieOut(
                okres=wynik.okres,
                ofwca_id=r.ofwca_id,
                ofwca_nazwa=r.ofwca_nazwa,
                liczba_transakcji=r.liczba_transakcji,
                suma_podstawy=r.suma_podstawy,
                kwota=r.kwota,
            )
            for r in wynik.rozliczenia
        ],
    )
