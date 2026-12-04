"""Podsumowanie miesiaca (ekran 'Rozliczenie miesiaca') i jego zatwierdzanie."""

from datetime import date

from fastapi import APIRouter, HTTPException, status

from app.api.deps import SessionDep
from app.api.schemas import PodsumowanieMiesiacaOut, RozliczenieOut
from app.services.podsumowanie import podsumowanie_okresu
from app.services.zatwierdzanie import (
    cofnij_zatwierdzenie,
    zatwierdz,
    zatwierdzenie_okresu,
)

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


def _podsumowanie_out(session: SessionDep, miesiac: date) -> PodsumowanieMiesiacaOut:
    try:
        wynik = podsumowanie_okresu(session, miesiac)
    except ValueError as blad:
        # brak stawki / daty / dwie stawki: rozliczenie nie zgaduje
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(blad)) from blad
    if wynik is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Brak importów za {miesiac:%m/%Y}")

    z = zatwierdzenie_okresu(session, miesiac)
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
        status="zatwierdzone" if z else "szkic",
        data_zatwierdzenia=z.data_zatwierdzenia if z else None,
    )


@router.get("/{okres}")
def podsumowanie_miesiaca(session: SessionDep, okres: str) -> PodsumowanieMiesiacaOut:
    return _podsumowanie_out(session, _okres(okres))


@router.post("/{okres}/zatwierdzenie")
def zatwierdzenie(session: SessionDep, okres: str) -> PodsumowanieMiesiacaOut:
    """Zamraza rozliczenie; 409 juz zatwierdzone (handler w main), 404 brak importow,
    422 transakcje do wyjasnienia."""
    miesiac = _okres(okres)
    try:
        zatwierdz(session, miesiac, date.today())
    except LookupError as blad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(blad)) from blad
    except ValueError as blad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(blad)) from blad
    session.commit()
    return _podsumowanie_out(session, miesiac)


@router.delete("/{okres}/zatwierdzenie", status_code=status.HTTP_204_NO_CONTENT)
def cofniecie_zatwierdzenia(session: SessionDep, okres: str) -> None:
    try:
        cofnij_zatwierdzenie(session, _okres(okres))
    except LookupError as blad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(blad)) from blad
    session.commit()
