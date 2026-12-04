from datetime import date
from decimal import Decimal

from app.services.importer import importuj_raport
from app.services.rozliczenie import sumy_per_ofwca, sumy_per_ofwca_z_bazy
from app.tables import (
    ImportBatch,
    Ofwca,
    OfwcaAlias,
    Produkt,
    RodzajOfwca,
    Transakcja,
)
from sqlalchemy import select


def _import(session, plik) -> ImportBatch:
    batch = importuj_raport(session, plik, "UNIQA")
    session.commit()
    return batch


def test_z_bazy_rowne_z_csv(baza_seed, uniqa_plik, transactions, stawki):
    batch = _import(baza_seed, uniqa_plik)

    # w fixture alias = imie_nazwisko, wiec klucze obu wynikow sa te same
    z_csv = sumy_per_ofwca(transactions, stawki, {"Właścicielka Demo"})
    assert sumy_per_ofwca_z_bazy(baza_seed, batch) == z_csv


def test_z_bazy_suma_jana_369(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)

    wynik = sumy_per_ofwca_z_bazy(baza_seed, batch)
    assert wynik["Jan Testowy"] == Decimal("369.00")


def test_z_bazy_suma_anny_234_50(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)

    wynik = sumy_per_ofwca_z_bazy(baza_seed, batch)
    assert wynik["Anna Przykładowa"] == Decimal("234.50")


def test_z_bazy_wlascicielka_pominieta(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)

    wynik = sumy_per_ofwca_z_bazy(baza_seed, batch)
    assert "Właścicielka Demo" not in wynik


def test_z_bazy_pracownik_pominiety(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    # fixture nie ma transakcji pracownika: Anna staje sie pracownikiem
    anna = baza_seed.scalars(
        select(Ofwca).where(Ofwca.imie_nazwisko == "Anna Przykładowa")
    ).one()
    anna.rodzaj = RodzajOfwca.PRACOWNIK
    baza_seed.commit()

    wynik = sumy_per_ofwca_z_bazy(baza_seed, batch)
    assert "Anna Przykładowa" not in wynik
    assert wynik["Jan Testowy"] == Decimal("369.00")


def test_z_bazy_klucz_to_osoba_nie_alias(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    # Jan ma po imporcie dwa aliasy, oba rozne od imie_nazwisko
    alias_jana = baza_seed.scalars(
        select(OfwcaAlias).where(OfwcaAlias.alias == "Jan Testowy")
    ).one()
    alias_jana.alias = "jtestowy"
    baza_seed.add(
        OfwcaAlias(alias="jt", ofwca=alias_jana.ofwca, towarzystwo=batch.towarzystwo)
    )
    baza_seed.commit()

    wynik = sumy_per_ofwca_z_bazy(baza_seed, batch)
    assert wynik["Jan Testowy"] == Decimal("369.00")
    assert "jtestowy" not in wynik
    assert "jt" not in wynik


def test_z_bazy_tylko_transakcje_z_tego_importu(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    jan = baza_seed.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")).one()
    cp = baza_seed.scalars(select(Produkt).where(Produkt.kod_produktu == "CP UNIQA")).one()
    inny = ImportBatch(
        towarzystwo=batch.towarzystwo, okres=date(2026, 9, 1), plik_hash="inny"
    )
    baza_seed.add(
        Transakcja(
            batch=inny,
            produkt=cp,
            ofwca=jan,
            nr_polisy="900000099",
            data_sprzedazy=date(2026, 9, 3),
            typ_polisy=None,
            czy_ac=False,
            czy_korekta=False,
            podstawa_grosze=100000,
            prowizja_tu_grosze=11000,
        )
    )
    baza_seed.commit()

    assert sumy_per_ofwca_z_bazy(baza_seed, batch)["Jan Testowy"] == Decimal("369.00")
    assert sumy_per_ofwca_z_bazy(baza_seed, inny) == {"Jan Testowy": Decimal("90.00")}
