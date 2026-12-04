from datetime import date
from decimal import Decimal

import pytest
from app.services.importer import importuj_raport
from app.services.kwoty import na_zlote
from app.services.zatwierdzanie import (
    _transakcje,
    OkresZatwierdzony,
    cofnij_zatwierdzenie,
    sprawdz_otwarty,
    zatwierdz,
    zatwierdzenie_okresu,
)
from app.tables import Ofwca, Produkt, Transakcja, ZatwierdzonaProwizja, Zatwierdzenie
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
