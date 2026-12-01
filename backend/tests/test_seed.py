from app.services.stawki import load_stawki_z_bazy
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, StawkaTable, Towarzystwo
from sqlalchemy import select


def test_seed_liczby(baza_seed):
    assert len(baza_seed.scalars(select(Towarzystwo)).all()) == 1
    assert len(baza_seed.scalars(select(Ofwca)).all()) == 4
    assert len(baza_seed.scalars(select(OfwcaAlias)).all()) == 4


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
