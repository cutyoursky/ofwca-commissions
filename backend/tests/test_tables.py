from datetime import date

import pytest
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, StawkaTable, Towarzystwo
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
