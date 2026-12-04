import pytest
from app.db import make_engine
from app.tables import ImportBatch, Transakcja
from scripts import importuj_raport
from sqlalchemy import select
from sqlalchemy.orm import Session

RAPORT = "uniqa_panel_agenta_sample.xlsx"


def _uruchom(monkeypatch, *argumenty):
    monkeypatch.setattr("sys.argv", ["importuj_raport", *argumenty])
    importuj_raport.main()


def test_skrypt_zapisuje_import_w_bazie(baza_url, monkeypatch):
    _uruchom(monkeypatch, RAPORT)

    engine = make_engine(baza_url)
    with Session(engine) as s:
        batch = s.scalars(select(ImportBatch)).one()
        assert batch.suma_kontrolna_grosze == 80925
        assert len(s.scalars(select(Transakcja)).all()) == 7
    engine.dispose()


def test_skrypt_wypisuje_podsumowanie(baza_url, monkeypatch, capsys):
    _uruchom(monkeypatch, RAPORT)

    wyjscie = capsys.readouterr().out
    assert "08/2026" in wyjscie
    assert "Transakcji: 7" in wyjscie
    assert "809.25" in wyjscie


def test_skrypt_ten_sam_plik_drugi_raz_czytelny_blad(baza_url, monkeypatch):
    _uruchom(monkeypatch, RAPORT)

    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch, RAPORT)
    assert "zaimportowany" in str(wyjscie.value.code)


def test_skrypt_bez_argumentu_instrukcja(baza_url, monkeypatch):
    with pytest.raises(SystemExit) as wyjscie:
        _uruchom(monkeypatch)
    assert "Użycie" in str(wyjscie.value.code)


def test_skrypt_importuje_raport_pzu_z_nazwa_tu(baza_url, monkeypatch, capsys):
    _uruchom(monkeypatch, "pzu_sample.xlsx", "PZU")

    assert "Transakcji: 6" in capsys.readouterr().out
    engine = make_engine(baza_url)
    with Session(engine) as s:
        batch = s.scalars(select(ImportBatch)).one()
        assert batch.towarzystwo.nazwa == "PZU"
        assert batch.suma_kontrolna_grosze == 50466
    engine.dispose()
