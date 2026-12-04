import shutil
from pathlib import Path

import pytest
from app.db import make_engine
from app.tables import Ofwca, StawkaTable
from scripts import importuj_raport, porownaj_baza_csv
from sqlalchemy import select
from sqlalchemy.orm import Session

FIXTURES = Path(__file__).parent / "fixtures"
RAPORT = "uniqa_panel_agenta_sample.xlsx"


def _uruchom(monkeypatch, modul, *argumenty):
    monkeypatch.setattr("sys.argv", ["skrypt", *argumenty])
    modul.main()


@pytest.fixture
def dane(baza_url, tmp_path, monkeypatch, capsys):
    """DATA_DIR jak u Igora: raport + stawki.csv; raport juz zaimportowany do bazy."""
    data_dir = tmp_path / "dane"
    data_dir.mkdir()
    shutil.copy(FIXTURES / RAPORT, data_dir / RAPORT)
    shutil.copy(FIXTURES / "stawki_sample.csv", data_dir / "stawki.csv")
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("WLASCICIELKA_ALIASY", "Właścicielka Demo")

    _uruchom(monkeypatch, importuj_raport, RAPORT)
    capsys.readouterr()
    return baza_url


def test_porownaj_zgodne(dane, monkeypatch, capsys):
    _uruchom(monkeypatch, porownaj_baza_csv, RAPORT)

    linie = capsys.readouterr().out.splitlines()
    assert "Jan Testowy: CSV 369.00 | baza 369.00" in linie
    assert "Anna Przykładowa: CSV 234.50 | baza 234.50" in linie
    assert "WYNIK: zgodne" in linie


def test_porownaj_roznica_stawki_konczy_bledem(dane, monkeypatch, capsys):
    # w bazie Jan dostaje 10% zamiast 9% na CP UNIQA bez AC
    engine = make_engine(dane)
    with Session(engine) as s:
        stawka = s.scalars(
            select(StawkaTable)
            .join(StawkaTable.ofwca)
            .where(
                Ofwca.imie_nazwisko == "Jan Testowy",
                StawkaTable.procent_setne == 900,
                StawkaTable.czy_ac.is_(False),
            )
        ).one()
        stawka.procent_setne = 1000
        s.commit()
    engine.dispose()

    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, porownaj_baza_csv, RAPORT)
    assert "WYNIK: różnice: 1" in str(wyjscie.value.code)
    linie = capsys.readouterr().out.splitlines()
    # CP UNIQA bez AC: 1000 - 200 + 1500 = 2300 po 10% = 230 (zamiast 207); SM 162
    assert "Jan Testowy: CSV 369.00 | baza 392.00  <-- RÓŻNICA" in linie
    assert "Anna Przykładowa: CSV 234.50 | baza 234.50" in linie


def test_porownaj_plik_nie_zaimportowany(baza_url, tmp_path, monkeypatch):
    monkeypatch.setenv("WLASCICIELKA_ALIASY", "Właścicielka Demo")
    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, porownaj_baza_csv, RAPORT)
    assert "nie był importowany" in str(wyjscie.value.code)


def test_porownaj_bez_argumentu_instrukcja(dane, monkeypatch):
    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, porownaj_baza_csv)
    assert "Użycie" in str(wyjscie.value.code)
