import pytest
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, Towarzystwo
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
