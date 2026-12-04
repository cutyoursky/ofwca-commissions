from datetime import date
from decimal import Decimal

import pytest
from app.services.importer import importuj_raport
from app.services.podsumowanie import podsumowanie_okresu
from app.tables import ImportBatch, Ofwca, Produkt, Transakcja
from sqlalchemy import select

SIERPIEN = date(2026, 8, 1)


@pytest.fixture
def po_imporcie(baza_seed, uniqa_plik):
    importuj_raport(baza_seed, uniqa_plik, "UNIQA")
    baza_seed.commit()
    return baza_seed


def _dodaj_import(session, okres, podstawa_grosze, prowizja_tu_grosze, plik_hash):
    """Drugi import z jedna transakcja Jana na SM (20% od 2026-01-01)."""
    batch = ImportBatch(
        towarzystwo=session.scalars(select(ImportBatch)).first().towarzystwo,
        okres=okres,
        plik_hash=plik_hash,
    )
    session.add(
        Transakcja(
            batch=batch,
            produkt=session.scalars(select(Produkt).where(Produkt.kod_produktu == "SM")).one(),
            ofwca=session.scalars(
                select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")
            ).one(),
            nr_polisy="900000099",
            data_sprzedazy=date(2026, 8, 3),
            typ_polisy=None,
            czy_ac=False,
            czy_korekta=False,
            podstawa_grosze=podstawa_grosze,
            prowizja_tu_grosze=prowizja_tu_grosze,
        )
    )
    session.commit()


def test_podsumowanie_kwoty_glowne(po_imporcie):
    wynik = podsumowanie_okresu(po_imporcie, SIERPIEN)

    assert wynik.okres == SIERPIEN
    assert wynik.prowizja_tu == Decimal("809.25")
    assert wynik.wyplaty_ofwca == Decimal("603.50")
    assert wynik.marza == Decimal("205.75")


def test_podsumowanie_pozycje_tylko_ofwca_po_nazwie(po_imporcie):
    wynik = podsumowanie_okresu(po_imporcie, SIERPIEN)

    assert [r.ofwca_nazwa for r in wynik.rozliczenia] == ["Anna Przykładowa", "Jan Testowy"]


def test_podsumowanie_pozycja_jana(po_imporcie):
    jan = podsumowanie_okresu(po_imporcie, SIERPIEN).rozliczenia[1]

    assert jan.ofwca_id == po_imporcie.scalars(
        select(Ofwca.id).where(Ofwca.imie_nazwisko == "Jan Testowy")
    ).one()
    assert jan.liczba_transakcji == 4
    assert jan.suma_podstawy == Decimal("3110.00")  # 1000 + 810 - 200 + 1500
    assert jan.kwota == Decimal("369.00")


def test_podsumowanie_pozycja_anny(po_imporcie):
    anna = podsumowanie_okresu(po_imporcie, SIERPIEN).rozliczenia[0]

    assert anna.liczba_transakcji == 2
    assert anna.suma_podstawy == Decimal("1805.53")
    assert anna.kwota == Decimal("234.50")


def test_podsumowanie_brak_importow_none(po_imporcie):
    assert podsumowanie_okresu(po_imporcie, date(2026, 9, 1)) is None


def test_podsumowanie_dwa_importy_w_okresie_sumowane(po_imporcie):
    # +1000 podstawy na SM po 20% = +200 dla Jana; TU placi +110
    _dodaj_import(po_imporcie, SIERPIEN, 100000, 11000, "drugi")

    wynik = podsumowanie_okresu(po_imporcie, SIERPIEN)
    jan = wynik.rozliczenia[1]
    assert jan.liczba_transakcji == 5
    assert jan.kwota == Decimal("569.00")
    assert wynik.prowizja_tu == Decimal("919.25")
    assert wynik.marza == Decimal("919.25") - Decimal("803.50")


def test_podsumowanie_import_z_innego_okresu_pominiety(po_imporcie):
    _dodaj_import(po_imporcie, date(2026, 9, 1), 100000, 11000, "wrzesien")

    wynik = podsumowanie_okresu(po_imporcie, SIERPIEN)
    assert wynik.prowizja_tu == Decimal("809.25")
    assert wynik.rozliczenia[1].kwota == Decimal("369.00")
