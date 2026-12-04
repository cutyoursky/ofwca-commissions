from pathlib import Path

import pytest
from app.services.seed import seed_osoby
from app.services.stawki import load_stawki_z_bazy
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, StawkaTable, Towarzystwo
from sqlalchemy import select

OSOBY_FIXTURE = Path(__file__).parent / "fixtures" / "osoby_sample.csv"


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


# ---------- seed_osoby na bazie z danymi: dopisuje tylko brakujace ----------


def _csv(tmp_path, *wiersze) -> Path:
    sciezka = tmp_path / "osoby.csv"
    sciezka.write_text(
        "towarzystwo;alias;imie_nazwisko;rodzaj\n" + "".join(w + "\n" for w in wiersze),
        encoding="utf-8",
    )
    return sciezka


def test_seed_osoby_drugi_raz_nic_nie_dubluje(baza_osoby):
    dodane = seed_osoby(baza_osoby, OSOBY_FIXTURE)
    baza_osoby.commit()

    assert dodane == 0
    assert len(baza_osoby.scalars(select(Towarzystwo)).all()) == 2
    assert len(baza_osoby.scalars(select(Ofwca)).all()) == 4
    assert len(baza_osoby.scalars(select(OfwcaAlias)).all()) == 7


def test_seed_osoby_dopisuje_alias_istniejacej_osobie(session, tmp_path):
    seed_osoby(session, _csv(tmp_path, "UNIQA;Jan Testowy;Jan Testowy;ofwca"))
    session.commit()

    dodane = seed_osoby(
        session,
        _csv(tmp_path, "UNIQA;Jan Testowy;Jan Testowy;ofwca", "PZU;JTESTOWY;Jan Testowy;ofwca"),
    )
    session.commit()

    assert dodane == 1
    assert len(session.scalars(select(Ofwca)).all()) == 1
    nowy = session.scalars(select(OfwcaAlias).where(OfwcaAlias.alias == "JTESTOWY")).one()
    assert nowy.ofwca.imie_nazwisko == "Jan Testowy"
    assert nowy.towarzystwo.nazwa == "PZU"
    assert nowy.towarzystwo.parser_key == "pzu"


def test_seed_osoby_alias_innej_osoby_to_blad(baza_osoby, tmp_path):
    with pytest.raises(ValueError, match="JTESTOWY.*Jan Testowy"):
        seed_osoby(baza_osoby, _csv(tmp_path, "PZU;JTESTOWY;Anna Przykładowa;ofwca"))


def test_seed_osoby_nieznane_towarzystwo_to_czytelny_blad(session, tmp_path):
    with pytest.raises(ValueError, match="Nieznane towarzystwo: HESTIA"):
        seed_osoby(session, _csv(tmp_path, "HESTIA;X;Jan Testowy;ofwca"))
