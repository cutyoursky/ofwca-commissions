from dataclasses import replace
from datetime import date
from pathlib import Path
from decimal import Decimal

import pytest
from app.parsers import PARSERY
from app.parsers.uniqa_panel import parse
from app.services.importer import PlikJuzZaimportowany, importuj_raport, usun_import
from app.services.kwoty import na_grosze
from app.tables import ImportBatch, Produkt, RodzajOfwca, Towarzystwo, Transakcja
from sqlalchemy import select


def test_import_fixture_7_transakcji(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    transakcje = baza_seed.scalars(select(Transakcja)).all()
    assert len(transakcje) == 7


def test_import_okladka(baza_seed, uniqa_plik):
    batch = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    assert batch.okres == date(2026, 8, 1)
    assert batch.suma_kontrolna_grosze == 80925
    assert len(batch.plik_hash) == 64
    assert batch.towarzystwo.nazwa == "UNIQA"


def test_import_zawartosc_jak_w_raporcie(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    # w fixture alias = imie_nazwisko, wiec mozna je porownac wprost
    z_bazy = {
        (
            t.nr_polisy,
            t.produkt.kod_produktu,
            t.ofwca.imie_nazwisko,
            t.data_sprzedazy,
            t.typ_polisy,
            t.czy_korekta,
            t.czy_ac,
            t.podstawa_grosze,
            t.prowizja_tu_grosze,
        )
        for t in baza_seed.scalars(select(Transakcja)).all()
    }
    z_raportu = {
        (
            tx.nr_polisy,
            tx.kod_produktu,
            tx.ofwca_alias,
            tx.data_sprzedazy,
            tx.typ_polisy,
            tx.czy_korekta,
            tx.czy_ac,
            na_grosze(tx.podstawa),
            na_grosze(tx.prowizja_tu),
        )
        for tx in parse(uniqa_plik).transactions
    }
    assert z_bazy == z_raportu


def test_import_korekta_ujemna(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    korekty = baza_seed.scalars(
        select(Transakcja).where(Transakcja.czy_korekta.is_(True))
    ).all()
    assert len(korekty) == 1
    assert korekty[0].podstawa_grosze == -20000


def test_import_wlascicielka_tez_importowana(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    transakcje = baza_seed.scalars(select(Transakcja)).all()
    wlascicielki = [t for t in transakcje if t.ofwca.rodzaj == RodzajOfwca.WLASCICIELKA]
    assert len(wlascicielki) == 1


def test_import_tworzy_brakujace_produkty(baza_osoby, uniqa_plik):
    importuj_raport(baza_osoby, uniqa_plik, "UNIQA")
    baza_osoby.commit()

    produkty = baza_osoby.scalars(select(Produkt)).all()
    kody_z_bazy = [p.kod_produktu for p in produkty]
    kody_z_raportu = {tx.kod_produktu for tx in parse(uniqa_plik).transactions}
    assert len(kody_z_bazy) == len(kody_z_raportu)
    assert set(kody_z_bazy) == kody_z_raportu


def test_import_ten_sam_plik_blad(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    with pytest.raises(ValueError, match="zaimportowany"):
        importuj_raport(baza_seed, uniqa_plik, "UNIQA")


def test_import_nieznane_aliasy_wszystkie_w_bledzie(session, uniqa_plik):
    session.add(Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel"))
    session.commit()

    with pytest.raises(ValueError, match="Nieznane aliasy") as blad:
        importuj_raport(session, uniqa_plik, "UNIQA")
    komunikat = str(blad.value)
    assert "Jan Testowy" in komunikat
    assert "Anna Przykładowa" in komunikat
    assert "Właścicielka Demo" in komunikat


def _raport_z_suma(monkeypatch, suma):
    # podmieniamy parse w importerze: ten sam raport, inna suma kontrolna na okladce
    oryginal = parse

    def parse_z_inna_suma(path):
        raport = oryginal(path)
        return replace(raport, summary=replace(raport.summary, suma_kontrolna=suma))

    monkeypatch.setitem(PARSERY, "uniqa_panel", parse_z_inna_suma)


def test_import_suma_kontrolna_niezgodna_blad(baza_seed, uniqa_plik, monkeypatch):
    _raport_z_suma(monkeypatch, Decimal("900.00"))

    with pytest.raises(ValueError, match="Suma kontrolna") as blad:
        importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    komunikat = str(blad.value)
    assert "809.25" in komunikat
    assert "900.00" in komunikat
    assert len(baza_seed.new) == 0


def test_import_bez_sumy_kontrolnej_pomija_kontrole(baza_seed, uniqa_plik, monkeypatch):
    _raport_z_suma(monkeypatch, None)

    batch = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    assert batch.suma_kontrolna_grosze is None
    assert len(baza_seed.scalars(select(Transakcja)).all()) == 7


def test_import_ten_sam_plik_wlasny_wyjatek(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    with pytest.raises(PlikJuzZaimportowany):
        importuj_raport(baza_seed, uniqa_plik, "UNIQA")


def test_import_nieznane_aliasy_to_nie_plik_juz_zaimportowany(session, uniqa_plik):
    session.add(Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel"))
    session.commit()

    with pytest.raises(ValueError) as blad:
        importuj_raport(session, uniqa_plik, "UNIQA")
    assert not isinstance(blad.value, PlikJuzZaimportowany)


# ---------- usun_import ----------


def test_usun_import_usuwa_batch_i_transakcje(baza_seed, uniqa_plik):
    batch = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    usun_import(baza_seed, batch)
    baza_seed.commit()

    assert baza_seed.scalars(select(ImportBatch)).all() == []
    assert baza_seed.scalars(select(Transakcja)).all() == []


def test_usun_import_zostawia_inne_importy(baza_seed, uniqa_plik, monkeypatch):
    pierwszy = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    monkeypatch.setattr("app.services.importer.hash_pliku", lambda path: "inny-hash")
    drugi = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    usun_import(baza_seed, pierwszy)
    baza_seed.commit()

    assert [b.id for b in baza_seed.scalars(select(ImportBatch))] == [drugi.id]
    assert {t.batch_id for t in baza_seed.scalars(select(Transakcja))} == {drugi.id}
    assert len(baza_seed.scalars(select(Transakcja)).all()) == 7


def test_usun_import_ten_sam_plik_mozna_wgrac_ponownie(baza_seed, uniqa_plik):
    batch = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()
    usun_import(baza_seed, batch)
    baza_seed.commit()

    ponownie = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()

    assert ponownie.okres == date(2026, 8, 1)
    assert len(baza_seed.scalars(select(Transakcja)).all()) == 7


# ---------- wybor parsera po Towarzystwo.parser_key ----------

PZU_PLIK = Path(__file__).parent / "fixtures" / "pzu_sample.xlsx"


def test_import_pzu_parserem_pzu(baza_seed):
    batch = importuj_raport(baza_seed, PZU_PLIK, "PZU")
    baza_seed.commit()

    assert batch.towarzystwo.nazwa == "PZU"
    assert batch.okres == date(2026, 9, 1)
    assert batch.suma_kontrolna_grosze == 50466
    transakcje = baza_seed.scalars(
        select(Transakcja).where(Transakcja.batch_id == batch.id).order_by(Transakcja.id)
    ).all()
    assert len(transakcje) == 6
    t = transakcje[1]
    assert t.nr_polisy == "PZU-TEST-0002"
    assert t.produkt.kod_produktu == "PZU Auto AC"
    assert t.produkt.towarzystwo.nazwa == "PZU"
    assert t.ofwca.imie_nazwisko == "Jan Testowy"
    assert t.data_sprzedazy == date(2026, 9, 10)
    assert t.typ_polisy == "wznowienie"
    assert t.czy_ac is True
    assert t.czy_korekta is False
    assert t.podstawa_grosze == 250050
    assert t.prowizja_tu_grosze == 30006


def test_import_pzu_aliasy_tylko_z_pzu(baza_seed):
    """Aliasy UNIQA nie pasuja do raportu PZU: raport UNIQA wgrany jako PZU -> blad parsera."""
    with pytest.raises(ValueError, match="PZU"):
        importuj_raport(baza_seed, Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx", "PZU")
    assert len(baza_seed.new) == 0


def test_import_tu_bez_parsera_blad(session):
    session.add(Towarzystwo(nazwa="HESTIA", parser_key="hestia"))
    session.commit()

    with pytest.raises(ValueError, match="Brak parsera dla HESTIA"):
        importuj_raport(session, PZU_PLIK, "HESTIA")
