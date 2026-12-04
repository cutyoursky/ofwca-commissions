"""Importy raportow: upload pliku, lista importow, transakcje importu."""

import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import SessionDep
from app.api.schemas import ImportBatchOut, TransakcjaOut
from app.services.importer import PlikJuzZaimportowany, importuj_raport, usun_import
from app.services.kwoty import na_zlote
from app.services.rozliczenie import OcenaTransakcji, ocen_import
from app.tables import ImportBatch, Towarzystwo, Transakcja

router = APIRouter(prefix="/api/importy")

# parser_key -> czy umiemy czytac raporty tego TU (etap 5 dopisze kolejne)
OBSLUGIWANE_PARSERY = {"uniqa_panel"}


def _importy_out(session: Session, importy: list[ImportBatch]) -> list[ImportBatchOut]:
    """ImportBatch + sumy z transakcji (jedno zapytanie GROUP BY dla calej listy)."""
    sumy = {
        batch_id: (liczba, podstawa, prowizja)
        for batch_id, liczba, podstawa, prowizja in session.execute(
            select(
                Transakcja.batch_id,
                func.count(),
                func.sum(Transakcja.podstawa_grosze),
                func.sum(Transakcja.prowizja_tu_grosze),
            )
            .where(Transakcja.batch_id.in_([b.id for b in importy]))
            .group_by(Transakcja.batch_id)
        )
    }
    wynik = []
    for b in importy:
        liczba, podstawa, prowizja = sumy.get(b.id, (0, 0, 0))
        kontrolna = b.suma_kontrolna_grosze
        wynik.append(
            ImportBatchOut(
                id=b.id,
                towarzystwo_id=b.towarzystwo_id,
                okres=b.okres,
                plik_hash=b.plik_hash,
                liczba_transakcji=liczba,
                suma_podstawy=na_zlote(podstawa),
                suma_prowizji_tu=na_zlote(prowizja),
                suma_kontrolna_raportu=na_zlote(kontrolna) if kontrolna is not None else None,
            )
        )
    return wynik


@router.post("", status_code=status.HTTP_201_CREATED)
def importuj(
    session: SessionDep,
    plik: Annotated[UploadFile, File()],
    towarzystwo_id: Annotated[int, Form(alias="towarzystwoId")],
) -> ImportBatchOut:
    tu = session.get(Towarzystwo, towarzystwo_id)
    if tu is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie ma takiego towarzystwa")
    if tu.parser_key not in OBSLUGIWANE_PARSERY:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Brak parsera dla {tu.nazwa} ({tu.parser_key})",
        )

    # importer czyta plik ze sciezki: zapisujemy upload w katalogu tymczasowym
    # pod nazwa od uzytkownika (komunikaty bledow podaja te nazwe, nie losowa)
    with tempfile.TemporaryDirectory() as katalog:
        sciezka = Path(katalog) / (Path(plik.filename or "").name or "raport")
        sciezka.write_bytes(plik.file.read())
        try:
            batch = importuj_raport(session, sciezka, tu.nazwa)
            session.commit()
        except PlikJuzZaimportowany as blad:
            raise HTTPException(status.HTTP_409_CONFLICT, str(blad)) from blad
        except ValueError as blad:
            # kontrole importu (aliasy, suma) i pliki, ktorych parser nie umie przeczytac;
            # KeyError itp. to bledy w kodzie -> 500, nie 422
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"Nie udało się zaimportować: {blad}"
            ) from blad

    return _importy_out(session, [batch])[0]


@router.get("")
def lista_importow(session: SessionDep) -> list[ImportBatchOut]:
    importy = session.scalars(
        select(ImportBatch).order_by(ImportBatch.okres.desc(), ImportBatch.id.desc())
    ).all()
    return _importy_out(session, list(importy))


@router.delete("/{import_id}", status_code=status.HTTP_204_NO_CONTENT)
def usun(session: SessionDep, import_id: int) -> None:
    batch = session.get(ImportBatch, import_id)
    if batch is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie ma takiego importu")
    usun_import(session, batch)
    session.commit()


@router.get("/{import_id}/transakcje")
def transakcje_importu(session: SessionDep, import_id: int) -> list[TransakcjaOut]:
    batch = session.get(ImportBatch, import_id)
    if batch is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie ma takiego importu")

    return [transakcja_out(o) for o in ocen_import(session, batch)]


def transakcja_out(ocena: OcenaTransakcji) -> TransakcjaOut:
    """Transakcja z bazy + wynik przypisania stawki -> odpowiedz API."""
    t = ocena.transakcja
    return TransakcjaOut(
        id=t.id,
        batch_id=t.batch_id,
        nr_polisy=t.nr_polisy,
        produkt_id=t.produkt_id,
        ofwca_id=t.ofwca_id,
        data_sprzedazy=t.data_sprzedazy,
        typ_polisy=t.typ_polisy,
        czy_ac=t.czy_ac,
        czy_korekta=t.czy_korekta,
        podstawa=na_zlote(t.podstawa_grosze),
        prowizja_tu=na_zlote(t.prowizja_tu_grosze),
        stawka_id=ocena.stawka_id,
        prowizja_ofwca=ocena.prowizja,
        problemy=list(ocena.problemy),
    )
