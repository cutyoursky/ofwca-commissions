from datetime import date
from decimal import Decimal

from app.services.importer import importuj_raport
from app.services.rozliczenie import do_wyjasnienia, ocen_import
from app.tables import ImportBatch, Ofwca, Produkt, RodzajOfwca, StawkaTable, Transakcja
from sqlalchemy import select


def _import(session, plik) -> ImportBatch:
    batch = importuj_raport(session, plik, "UNIQA")
    session.commit()
    return batch


def _osoba(session, nazwa) -> Ofwca:
    return session.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == nazwa)).one()


def _transakcja_jana(session, batch, kod_produktu="CP UNIQA", **pola) -> Transakcja:
    produkt = session.scalars(select(Produkt).where(Produkt.kod_produktu == kod_produktu)).one()
    t = Transakcja(
        batch=batch,
        produkt=produkt,
        ofwca=_osoba(session, "Jan Testowy"),
        nr_polisy=pola.get("nr_polisy", "900000099"),
        data_sprzedazy=pola.get("data_sprzedazy", date(2026, 8, 3)),
        typ_polisy=None,
        czy_ac=False,
        czy_korekta=False,
        podstawa_grosze=100000,
        prowizja_tu_grosze=11000,
    )
    session.add(t)
    session.commit()
    return t


def _ocena(oceny, transakcja):
    return next(o for o in oceny if o.transakcja.id == transakcja.id)


def test_ocena_obejmuje_wszystkie_transakcje_importu(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)

    oceny = ocen_import(baza_seed, batch)

    assert len(oceny) == 7
    assert [o.transakcja.id for o in oceny] == sorted(o.transakcja.id for o in oceny)


def test_ocena_ofwca_ma_stawke_i_prowizje_bez_problemow(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    jan = _osoba(baza_seed, "Jan Testowy")

    oceny_jana = [o for o in ocen_import(baza_seed, batch) if o.transakcja.ofwca_id == jan.id]

    assert sum(o.prowizja for o in oceny_jana) == Decimal("369.00")
    assert all(o.problemy == () for o in oceny_jana)
    stawki_jana = {s.id for s in baza_seed.scalars(select(StawkaTable).where(StawkaTable.ofwca_id == jan.id))}
    assert all(o.stawka_id in stawki_jana for o in oceny_jana)


def test_ocena_wybrana_stawka_to_ta_z_aneksu(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    t = _transakcja_jana(baza_seed, batch, kod_produktu="SM", data_sprzedazy=date(2025, 6, 1))

    o = _ocena(ocen_import(baza_seed, batch), t)

    stawka = baza_seed.get(StawkaTable, o.stawka_id)
    assert stawka.aneks_ref == "ANEKS-TEST-0"
    assert o.prowizja == Decimal("180.00")


def test_ocena_wlascicielka_i_pracownik_bez_stawki_i_problemow(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)

    nie_ofwca = [
        o
        for o in ocen_import(baza_seed, batch)
        if o.transakcja.ofwca.rodzaj != RodzajOfwca.OFWCA
    ]

    assert len(nie_ofwca) == 1  # w fixture jedna transakcja spoza OFWCA
    assert all(o.stawka_id is None for o in nie_ofwca)
    assert all(o.prowizja is None for o in nie_ofwca)
    assert all(o.problemy == () for o in nie_ofwca)


def test_ocena_brak_daty(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    t = _transakcja_jana(baza_seed, batch, data_sprzedazy=None)

    o = _ocena(ocen_import(baza_seed, batch), t)

    assert o.problemy == ("brak_daty",)
    assert o.stawka_id is None
    assert o.prowizja is None


def test_ocena_brak_stawki(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    t = _transakcja_jana(baza_seed, batch, data_sprzedazy=date(2020, 1, 1))

    o = _ocena(ocen_import(baza_seed, batch), t)

    assert o.problemy == ("brak_stawki",)
    assert o.prowizja is None


def test_ocena_kilka_stawek(baza_seed, uniqa_plik):
    batch = _import(baza_seed, uniqa_plik)
    t = _transakcja_jana(baza_seed, batch)
    # stawka Jana na CP UNIQA bez AC – pasuje do transakcji; dokladamy jej dubel
    wzor = baza_seed.scalars(
        select(StawkaTable).where(
            StawkaTable.aneks_ref == "ANEKS-TEST-1", StawkaTable.czy_ac.is_(False)
        )
    ).one()
    baza_seed.add(
        StawkaTable(
            ofwca=wzor.ofwca,
            produkt=wzor.produkt,
            typ_polisy=wzor.typ_polisy,
            czy_ac=wzor.czy_ac,
            procent_setne=1000,
            data_od=wzor.data_od,
            aneks_ref="ANEKS-DUBEL",
        )
    )
    baza_seed.commit()

    o = _ocena(ocen_import(baza_seed, batch), t)

    assert o.problemy == ("kilka_stawek",)
    assert o.stawka_id is None


def test_do_wyjasnienia_tylko_problemy_ze_wszystkich_importow(baza_seed, uniqa_plik):
    sierpien = _import(baza_seed, uniqa_plik)
    wrzesien = ImportBatch(towarzystwo=sierpien.towarzystwo, okres=date(2026, 9, 1), plik_hash="x")
    baza_seed.add(wrzesien)
    baza_seed.commit()
    bez_daty = _transakcja_jana(baza_seed, sierpien, data_sprzedazy=None, nr_polisy="900000001")
    bez_stawki = _transakcja_jana(baza_seed, wrzesien, data_sprzedazy=date(2020, 1, 1), nr_polisy="900000002")

    wynik = do_wyjasnienia(baza_seed)

    # najnowszy okres pierwszy
    assert [o.transakcja.id for o in wynik] == [bez_stawki.id, bez_daty.id]
    assert [o.problemy for o in wynik] == [("brak_stawki",), ("brak_daty",)]


def test_do_wyjasnienia_pusto_gdy_wszystko_ok(baza_seed, uniqa_plik):
    _import(baza_seed, uniqa_plik)

    assert do_wyjasnienia(baza_seed) == []
