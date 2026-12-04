from app.services.stawki import load_stawki_z_bazy
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, StawkaTable, Towarzystwo
from sqlalchemy import select


def test_seed_liczby(baza_seed):
    assert len(baza_seed.scalars(select(Towarzystwo)).all()) == 2
    assert len(baza_seed.scalars(select(Ofwca)).all()) == 4
    assert len(baza_seed.scalars(select(OfwcaAlias)).all()) == 7


def test_seed_pzu_parser_i_aliasy_tej_samej_osoby(baza_seed):
    pzu = baza_seed.scalars(select(Towarzystwo).where(Towarzystwo.nazwa == "PZU")).one()
    assert pzu.parser_key == "pzu"

    jan = baza_seed.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")).one()
    aliasy = baza_seed.scalars(select(OfwcaAlias).where(OfwcaAlias.ofwca_id == jan.id)).all()
    assert sorted((a.towarzystwo.nazwa, a.alias) for a in aliasy) == [
        ("PZU", "JTESTOWY"),
        ("UNIQA", "Jan Testowy"),
    ]


def test_seed_rodzaj_wlascicielki(baza_seed):

    wlascicielka = baza_seed.scalars(
        select(Ofwca).where(Ofwca.imie_nazwisko == "Właścicielka Demo")
    ).one()

    assert wlascicielka.rodzaj is RodzajOfwca.WLASCICIELKA


def test_seed_stawki_liczba(baza_seed):
    assert len(baza_seed.scalars(select(StawkaTable)).all()) == 7


def test_seed_produkty(baza_seed):
    assert len(baza_seed.scalars(select(Produkt)).all()) == 3


def test_seed_procent_setne(baza_seed):
    stawki = baza_seed.scalars(select(StawkaTable)).all()

    assert {s.procent_setne for s in stawki} == {900, 1300, 2000, 1800}


def test_baza_rowna_csv(baza_seed, stawki):
    tu = baza_seed.scalars(
        select(Towarzystwo).where(Towarzystwo.nazwa == "UNIQA")
    ).one()
    z_bazy = load_stawki_z_bazy(baza_seed, tu.id)

    assert len(z_bazy) == len(stawki)
    assert set(z_bazy) == set(stawki)
