from datetime import date
from decimal import Decimal

import pytest
from app.services.importer import importuj_raport, usun_import
from app.services.kwoty import na_zlote
from app.services.podsumowanie import podsumowanie_okresu
from app.services.rozliczenie import do_wyjasnienia, ocen_import
from app.services.stawki_edycja import usun_stawke
from app.services.zatwierdzanie import (
    _transakcje,
    OkresZatwierdzony,
    cofnij_zatwierdzenie,
    sprawdz_otwarty,
    zatwierdz,
    zatwierdzenie_okresu,
)
from app.tables import (
    ImportBatch,
    Ofwca,
    Produkt,
    StawkaTable,
    Transakcja,
    ZatwierdzonaProwizja,
    Zatwierdzenie,
)
from sqlalchemy import select

SIERPIEN = date(2026, 8, 1)
DZIS = date(2026, 9, 5)


@pytest.fixture
def po_imporcie(baza_seed, uniqa_plik):
    batch = importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()
    return baza_seed, batch


def _dodaj_transakcje_bez_daty(session, batch):
    session.add(
        Transakcja(
            batch=batch,
            produkt=session.scalars(select(Produkt).where(Produkt.kod_produktu == "CP UNIQA")).one(),
            ofwca=session.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")).one(),
            nr_polisy="900000099",
            data_sprzedazy=None,
            typ_polisy=None,
            czy_ac=False,
            czy_korekta=False,
            podstawa_grosze=100000,
            prowizja_tu_grosze=11000,
        )
    )
    session.commit()


def test_zatwierdz_zapisuje_okres_i_date(po_imporcie):
    session, _ = po_imporcie

    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    z = session.scalars(select(Zatwierdzenie)).one()
    assert z.okres == SIERPIEN
    assert z.data_zatwierdzenia == DZIS


def test_zatwierdz_zapisuje_prowizje_kazdej_transakcji_ofwca(po_imporcie):
    session, _ = po_imporcie

    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    zapisane = session.scalars(select(ZatwierdzonaProwizja)).all()
    assert len(zapisane) == 6  # 7 transakcji, 1 spoza OFWCA
    assert sum(na_zlote(z.prowizja_grosze) for z in zapisane) == Decimal("603.50")
    assert all(z.stawka.ofwca_id == z.transakcja.ofwca_id for z in zapisane)


def test_zatwierdz_drugi_raz_okres_zatwierdzony(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    with pytest.raises(OkresZatwierdzony, match="2026-08"):
        zatwierdz(session, SIERPIEN, DZIS)


def test_zatwierdz_bez_importow_lookup_error(baza_seed):
    with pytest.raises(LookupError, match="2026-08"):
        zatwierdz(baza_seed, SIERPIEN, DZIS)


def test_zatwierdz_z_problemami_value_error_nic_nie_zapisane(po_imporcie):
    session, batch = po_imporcie
    _dodaj_transakcje_bez_daty(session, batch)

    with pytest.raises(ValueError, match="1 transakcja do wyjaśnienia"):
        zatwierdz(session, SIERPIEN, DZIS)
    session.rollback()

    assert session.scalars(select(Zatwierdzenie)).all() == []
    assert session.scalars(select(ZatwierdzonaProwizja)).all() == []


def test_zatwierdzenie_okresu_i_sprawdz_otwarty(po_imporcie):
    session, _ = po_imporcie
    assert zatwierdzenie_okresu(session, SIERPIEN) is None
    sprawdz_otwarty(session, SIERPIEN)  # szkic: bez bledu

    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    assert zatwierdzenie_okresu(session, SIERPIEN).data_zatwierdzenia == DZIS
    with pytest.raises(OkresZatwierdzony, match="2026-08"):
        sprawdz_otwarty(session, SIERPIEN)


def test_cofnij_usuwa_zatwierdzenie_i_prowizje(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    cofnij_zatwierdzenie(session, SIERPIEN)
    session.commit()

    assert session.scalars(select(Zatwierdzenie)).all() == []
    assert session.scalars(select(ZatwierdzonaProwizja)).all() == []


def test_cofnij_niezatwierdzony_lookup_error(po_imporcie):
    session, _ = po_imporcie
    with pytest.raises(LookupError, match="nie jest zatwierdzone"):
        cofnij_zatwierdzenie(session, SIERPIEN)


def test_odmiana_transakcji():
    assert [_transakcje(n) for n in (1, 2, 5, 12, 22, 25)] == [
        "1 transakcja", "2 transakcje", "5 transakcji", "12 transakcji", "22 transakcje", "25 transakcji",
    ]


# ---------- zamrozenie: zatwierdzony okres liczy sie z zapisanych kwot ----------


def _zmien_stawki_jana(session):
    """Wszystkie stawki Jana od 2027 - na zywo jego transakcje z 2026 nie maja stawki."""
    jan = session.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")).one()
    for s in session.scalars(select(StawkaTable).where(StawkaTable.ofwca_id == jan.id)):
        s.data_od, s.data_do = date(2027, 1, 1), None
    session.commit()


def _podwoj_stawki(session):
    for s in session.scalars(select(StawkaTable)):
        s.procent_setne *= 2
    session.commit()


def test_zatwierdzone_podsumowanie_nie_zmienia_sie_po_zmianie_stawek(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    _podwoj_stawki(session)

    wynik = podsumowanie_okresu(session, SIERPIEN)
    assert wynik.wyplaty_ofwca == Decimal("603.50")
    assert {r.ofwca_nazwa: r.kwota for r in wynik.rozliczenia} == {
        "Anna Przykładowa": Decimal("234.50"),
        "Jan Testowy": Decimal("369.00"),
    }


def test_zatwierdzona_ocena_transakcji_z_zapisanej_prowizji(po_imporcie):
    session, batch = po_imporcie
    przed = {o.transakcja.id: (o.stawka_id, o.prowizja) for o in ocen_import(session, batch)}
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    _podwoj_stawki(session)

    po = {o.transakcja.id: (o.stawka_id, o.prowizja) for o in ocen_import(session, batch)}
    assert po == przed


def test_zatwierdzony_okres_bez_problemow_mimo_zmiany_stawek(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    _zmien_stawki_jana(session)

    assert do_wyjasnienia(session) == []
    assert podsumowanie_okresu(session, SIERPIEN).wyplaty_ofwca == Decimal("603.50")


def test_po_cofnieciu_znow_na_biezaco(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()
    _podwoj_stawki(session)

    cofnij_zatwierdzenie(session, SIERPIEN)
    session.commit()

    assert podsumowanie_okresu(session, SIERPIEN).wyplaty_ofwca == Decimal("1207.00")


# ---------- blokady w zatwierdzonym okresie ----------


def test_import_za_zatwierdzony_okres_blad_nic_nie_zapisane(po_imporcie, uniqa_plik, monkeypatch):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()
    # inny plik (inny hash) z tym samym okresem
    monkeypatch.setattr("app.services.importer.hash_pliku", lambda path: "inny-plik")

    with pytest.raises(OkresZatwierdzony, match="2026-08"):
        importuj_raport(session, uniqa_plik, "UNIQA")
    session.rollback()

    assert len(session.scalars(select(ImportBatch)).all()) == 1


def test_usun_import_z_zatwierdzonego_okresu_blad(po_imporcie):
    session, batch = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()

    with pytest.raises(OkresZatwierdzony, match="2026-08"):
        usun_import(session, batch)
    session.rollback()

    assert session.get(ImportBatch, batch.id) is not None


def test_usun_stawke_uzyta_w_zatwierdzonym_rozliczeniu_blad(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()
    uzyta = session.scalars(select(ZatwierdzonaProwizja)).first().stawka

    with pytest.raises(OkresZatwierdzony, match="zamknij"):
        usun_stawke(session, uzyta)


def test_usun_stawke_nieuzyta_ok_mimo_zatwierdzenia(po_imporcie):
    session, _ = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()
    # stawka Jana na SM z 2025 - nieuzyta w sierpniu 2026
    nieuzyta = session.scalars(select(StawkaTable).where(StawkaTable.aneks_ref == "ANEKS-TEST-0")).one()

    usun_stawke(session, nieuzyta)
    session.commit()

    assert session.get(StawkaTable, nieuzyta.id) is None


def test_po_cofnieciu_mozna_usunac_import(po_imporcie):
    session, batch = po_imporcie
    zatwierdz(session, SIERPIEN, DZIS)
    session.commit()
    cofnij_zatwierdzenie(session, SIERPIEN)
    session.commit()

    usun_import(session, batch)
    session.commit()

    assert session.get(ImportBatch, batch.id) is None
