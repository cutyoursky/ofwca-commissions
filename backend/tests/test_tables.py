from datetime import date

import pytest
from app.tables import (
    ImportBatch,
    Ofwca,
    OfwcaAlias,
    Produkt,
    RodzajOfwca,
    StawkaTable,
    Towarzystwo,
    Transakcja,
    ZatwierdzonaProwizja,
    Zatwierdzenie,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_towarzystwo_zapis_i_odczyt(session: Session):
    session.add(Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel"))
    session.commit()

    t = session.scalars(select(Towarzystwo)).one()

    assert t.nazwa == "UNIQA"
    assert t.parser_key == "uniqa_panel"
    assert t.id is not None


def test_ofwca_domyslne_flagi(session):
    session.add(Ofwca(imie_nazwisko="Jan Testowy"))
    session.commit()

    o = session.scalars(select(Ofwca)).one()

    assert o.aktywny is True
    assert o.rodzaj is RodzajOfwca.OFWCA


def test_ofwca_pracownik(session):
    session.add(Ofwca(imie_nazwisko="Jan Testowy", rodzaj="pracownik"))
    session.commit()

    o = session.scalars(select(Ofwca)).one()
    assert o.rodzaj is RodzajOfwca.PRACOWNIK


def test_alias_unikalny_w_tu(session):
    session.add(Towarzystwo(id=1, nazwa="UNIQA", parser_key="uniqa_panel"))
    session.add(Ofwca(id=1, imie_nazwisko="Jan Testowy"))
    session.add(Ofwca(id=2, imie_nazwisko="Anna Przykładowa"))
    session.commit()
    session.add(OfwcaAlias(alias="jtestowy", towarzystwo_id=1, ofwca_id=1))
    session.add(OfwcaAlias(alias="jtestowy", towarzystwo_id=1, ofwca_id=2))

    with pytest.raises(IntegrityError):
        session.commit()


def test_osoba_moze_miec_dwa_aliasy_w_tu(session):
    session.add(Towarzystwo(id=1, nazwa="UNIQA", parser_key="uniqa_panel"))
    session.add(Ofwca(id=1, imie_nazwisko="Jan Testowy"))
    session.commit()

    session.add(OfwcaAlias(alias="testowy", towarzystwo_id=1, ofwca_id=1))
    session.add(OfwcaAlias(alias="jtestowy", towarzystwo_id=1, ofwca_id=1))
    aliasy = session.scalars(select(OfwcaAlias)).all()
    assert len(aliasy) == 2


def test_produkt_kod_unikalny_w_tu(session):
    session.add(Towarzystwo(id=1, nazwa="UNIQA", parser_key="uniqa_panel"))
    session.commit()

    session.add(Produkt(id=1, kod_produktu="CP UNIQA", towarzystwo_id=1))
    session.add(Produkt(id=2, kod_produktu="CP UNIQA", towarzystwo_id=1))
    with pytest.raises(IntegrityError):
        session.commit()


def test_stawka_zapis_i_odczyt(session):
    session.add(Towarzystwo(id=1, nazwa="UNIQA", parser_key="uniqa_panel"))
    session.commit()
    session.add(Ofwca(id=1, imie_nazwisko="Jan Testowy"))
    session.add(Produkt(id=1, kod_produktu="CP UNIQA", towarzystwo_id=1))
    session.commit()

    session.add(
        StawkaTable(
            ofwca_id=1,
            produkt_id=1,
            procent_setne=900,
            data_od=date(2026, 1, 1),
            aneks_ref="ANEKS-TEST-1",
        )
    )
    session.commit()
    stawka = session.scalars(select(StawkaTable)).one()

    assert stawka.procent_setne == 900
    assert stawka.data_od == date(2026, 1, 1)
    assert stawka.typ_polisy is None
    assert stawka.czy_ac is None
    assert stawka.data_do is None


def test_alias_nieistniejaca_osoba(session):
    session.add(Towarzystwo(id=1, nazwa="UNIQA", parser_key="uniqa_panel"))
    session.commit()
    session.add(OfwcaAlias(alias="jtestowy", towarzystwo_id=1, ofwca_id=99))

    with pytest.raises(IntegrityError):
        session.commit()


def test_produkt_przez_relacje(session):
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    session.add(p)
    session.commit()

    assert p.towarzystwo_id == t.id


def test_ofwca_alias_przez_relacje(session):
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    o = Ofwca(imie_nazwisko="Jan Testowy")
    a = OfwcaAlias(alias="jtestowy", towarzystwo=t, ofwca=o)
    session.add(a)
    session.commit()

    assert a.towarzystwo_id == t.id
    assert a.ofwca_id == o.id


def test_stawka_przez_relacje(session):
    o = Ofwca(imie_nazwisko="Jan Testowy")
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    s = StawkaTable(
        ofwca=o,
        produkt=p,
        procent_setne=900,
        data_od=date(2026, 1, 1),
        aneks_ref="ANEKS-TEST-1",
    )
    session.add(s)
    session.commit()
    assert s.ofwca_id == o.id
    assert s.produkt_id == p.id


def test_import_batch_zapis_i_odczyt(session):
    tu = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    batch = ImportBatch(
        towarzystwo=tu,
        okres=date(2026, 8, 1),
        plik_hash="abc123",
        suma_kontrolna_grosze=80925,
    )

    session.add(batch)
    session.commit()

    wynik = session.scalars(select(ImportBatch)).one()
    assert wynik.okres == date(2026, 8, 1)
    assert wynik.plik_hash == "abc123"
    assert wynik.suma_kontrolna_grosze == 80925
    assert wynik.towarzystwo.nazwa == "UNIQA"


def test_import_btach_ten_sam_hash_blad(session):
    tu = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    batch = ImportBatch(
        towarzystwo=tu,
        okres=date(2026, 8, 1),
        plik_hash="abc123",
        suma_kontrolna_grosze=80925,
    )

    session.add(batch)
    session.commit()

    tu = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    batch = ImportBatch(
        towarzystwo=tu,
        okres=date(2026, 9, 1),
        plik_hash="abc123",
        suma_kontrolna_grosze=80925,
    )

    session.add(batch)
    with pytest.raises(IntegrityError):
        session.commit()


def test_transakcja_zapis_i_odczyt(session):
    o = Ofwca(imie_nazwisko="Jan Testowy")
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    batch = ImportBatch(
        towarzystwo=t,
        okres=date(2026,8,1),
        plik_hash="abc123",
        suma_kontrolna_grosze=80925
    )
    tx = Transakcja(
        batch=batch,
        produkt=p,
        ofwca=o,
        nr_polisy="POL-001",
        data_sprzedazy=date(2026, 8, 12),
        typ_polisy="nowa",
        czy_ac=True,
        czy_korekta=False,
        podstawa_grosze=100000,
        prowizja_tu_grosze=12000,
    )

    session.add(tx)
    session.commit()

    wynik = session.scalars(select(Transakcja)).one()
    assert wynik.nr_polisy == "POL-001"
    assert wynik.data_sprzedazy == date(2026, 8, 12)
    assert wynik.typ_polisy == "nowa"
    assert wynik.czy_ac is True
    assert wynik.czy_korekta is False
    assert wynik.podstawa_grosze == 100000
    assert wynik.prowizja_tu_grosze == 12000
    assert wynik.batch.plik_hash == "abc123"
    assert wynik.produkt.kod_produktu == "CP UNIQA"
    assert wynik.ofwca.imie_nazwisko == "Jan Testowy"

def test_transakcja_bez_ofwca_blad(session):
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    batch = ImportBatch(
        towarzystwo=t,
        okres=date(2026,8,1),
        plik_hash="abc123",
        suma_kontrolna_grosze=80925
    )
    tx = Transakcja(
        batch=batch,
        produkt=p,
        nr_polisy="POL-001",
        data_sprzedazy=date(2026, 8, 12),
        typ_polisy="nowa",
        czy_ac=True,
        czy_korekta=False,
        podstawa_grosze=100000,
        prowizja_tu_grosze=12000,
    )

    session.add(tx)
    with pytest.raises(IntegrityError):
        session.commit()


def test_zatwierdzenie_okres_unikalny(session):
    session.add(Zatwierdzenie(okres=date(2026, 8, 1), data_zatwierdzenia=date(2026, 9, 5)))
    session.commit()
    session.add(Zatwierdzenie(okres=date(2026, 8, 1), data_zatwierdzenia=date(2026, 9, 6)))

    with pytest.raises(IntegrityError):
        session.commit()


def test_zatwierdzona_prowizja_relacje(session):
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    o = Ofwca(imie_nazwisko="Jan Testowy")
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    st = StawkaTable(ofwca=o, produkt=p, procent_setne=900, data_od=date(2026, 1, 1), aneks_ref="A")
    b = ImportBatch(towarzystwo=t, okres=date(2026, 8, 1), plik_hash="h")
    tr = Transakcja(
        batch=b, produkt=p, ofwca=o, nr_polisy="900000001", data_sprzedazy=date(2026, 8, 3),
        typ_polisy=None, czy_ac=False, czy_korekta=False, podstawa_grosze=100000,
        prowizja_tu_grosze=11000,
    )
    z = Zatwierdzenie(okres=date(2026, 8, 1), data_zatwierdzenia=date(2026, 9, 5))
    session.add(ZatwierdzonaProwizja(zatwierdzenie=z, transakcja=tr, stawka=st, prowizja_grosze=9000))
    session.commit()

    zp = session.scalars(select(ZatwierdzonaProwizja)).one()
    assert zp.transakcja.nr_polisy == "900000001"
    assert zp.stawka.aneks_ref == "A"
    assert zp.zatwierdzenie.okres == date(2026, 8, 1)
    assert zp.prowizja_grosze == 9000
