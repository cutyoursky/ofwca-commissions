import pytest
from app.db import make_engine
from app.tables import StawkaTable
from scripts import importuj_raport, rozlicz_z_bazy
from sqlalchemy import delete
from sqlalchemy.orm import Session

RAPORT = "uniqa_panel_agenta_sample.xlsx"


def _uruchom(monkeypatch, modul, *argumenty):
    monkeypatch.setattr("sys.argv", ["skrypt", *argumenty])
    modul.main()


@pytest.fixture
def po_imporcie(baza_url, monkeypatch, capsys):
    _uruchom(monkeypatch, importuj_raport, RAPORT)
    capsys.readouterr()  # wyjscie importu nas tu nie interesuje
    return baza_url


def test_rozlicz_wypisuje_sumy_osob(po_imporcie, monkeypatch, capsys):
    _uruchom(monkeypatch, rozlicz_z_bazy, "2026-08")

    linie = capsys.readouterr().out.splitlines()
    assert "Anna Przykładowa: 234.50" in linie
    assert "Jan Testowy: 369.00" in linie
    assert "Razem OFWCA: 603.50" in linie


def test_rozlicz_wypisuje_okladke(po_imporcie, monkeypatch, capsys):
    _uruchom(monkeypatch, rozlicz_z_bazy, "2026-08")

    linie = capsys.readouterr().out.splitlines()
    assert "Okres: 08/2026" in linie
    assert "Do Wypłaty (TU): 809.25" in linie


def test_rozlicz_bez_wlascicielki_i_pracownika(po_imporcie, monkeypatch, capsys):
    _uruchom(monkeypatch, rozlicz_z_bazy, "2026-08")

    wyjscie = capsys.readouterr().out
    assert "Właścicielka Demo" not in wyjscie
    assert "Pracownik Demo" not in wyjscie


def test_rozlicz_brak_importu_za_okres(po_imporcie, monkeypatch):
    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, rozlicz_z_bazy, "2026-09")
    assert "Brak importu" in str(wyjscie.value.code)
    assert "09/2026" in str(wyjscie.value.code)


def test_rozlicz_zly_okres_instrukcja(po_imporcie, monkeypatch):
    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, rozlicz_z_bazy, "08/2026")
    assert "Użycie" in str(wyjscie.value.code)


def test_rozlicz_bez_argumentu_instrukcja(po_imporcie, monkeypatch):
    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, rozlicz_z_bazy)
    assert "Użycie" in str(wyjscie.value.code)


def test_rozlicz_brak_stawki_czytelny_blad(po_imporcie, monkeypatch):
    engine = make_engine(po_imporcie)
    with Session(engine) as s:
        s.execute(delete(StawkaTable))
        s.commit()
    engine.dispose()

    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, rozlicz_z_bazy, "2026-08")
    assert "Rozliczenie przerwane" in str(wyjscie.value.code)
    assert "Brak stawki" in str(wyjscie.value.code)
