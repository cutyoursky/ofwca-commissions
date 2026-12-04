from datetime import date
from decimal import Decimal

import pytest
from app.services.stawki_edycja import DaneStawki, dodaj_stawke, usun_stawke, zmien_stawke
from app.tables import Ofwca, Produkt, StawkaTable
from sqlalchemy import select


def _osoba(session, nazwa) -> Ofwca:
    return session.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == nazwa)).one()


def _produkt(session, kod) -> Produkt:
    return session.scalars(select(Produkt).where(Produkt.kod_produktu == kod)).one()


def _stawka(session, aneks, **warunki) -> StawkaTable:
    zapytanie = select(StawkaTable).where(StawkaTable.aneks_ref == aneks)
    for pole, wartosc in warunki.items():
        zapytanie = zapytanie.where(getattr(StawkaTable, pole) == wartosc)
    return session.scalars(zapytanie).one()


def _dane(session, **zmiany) -> DaneStawki:
    """Nowa stawka Anny na SM (w fixture Anna nie ma stawki na SM)."""
    pola = dict(
        ofwca_id=_osoba(session, "Anna Przykładowa").id,
        produkt_id=_produkt(session, "SM").id,
        typ_polisy=None,
        czy_ac=None,
        procent=Decimal("12.5"),
        data_od=date(2026, 1, 1),
        data_do=None,
        aneks_ref="ANEKS-NOWY",
    )
    pola.update(zmiany)
    return DaneStawki(**pola)


# ---------- dodaj_stawke ----------


def test_dodaj_zapisuje_wszystkie_pola(baza_seed):
    dane = _dane(baza_seed, typ_polisy="nowa", czy_ac=True, data_do=date(2026, 12, 31))

    stawka = dodaj_stawke(baza_seed, dane)
    baza_seed.commit()

    z_bazy = baza_seed.get(StawkaTable, stawka.id)
    assert z_bazy.ofwca_id == dane.ofwca_id
    assert z_bazy.produkt_id == dane.produkt_id
    assert z_bazy.typ_polisy == "nowa"
    assert z_bazy.czy_ac is True
    assert z_bazy.procent_setne == 1250
    assert z_bazy.data_od == date(2026, 1, 1)
    assert z_bazy.data_do == date(2026, 12, 31)
    assert z_bazy.aneks_ref == "ANEKS-NOWY"


def test_dodaj_nie_robi_commit(baza_seed):
    dodaj_stawke(baza_seed, _dane(baza_seed))
    baza_seed.rollback()

    assert baza_seed.scalars(select(StawkaTable).where(StawkaTable.aneks_ref == "ANEKS-NOWY")).all() == []


def test_dodaj_obcina_spacje_w_aneksie(baza_seed):
    stawka = dodaj_stawke(baza_seed, _dane(baza_seed, aneks_ref="  ANEKS-NOWY "))
    assert stawka.aneks_ref == "ANEKS-NOWY"


@pytest.mark.parametrize(
    ("zmiany", "komunikat"),
    [
        ({"procent": Decimal("0")}, "większa od 0"),
        ({"procent": Decimal("-1")}, "większa od 0"),
        ({"procent": Decimal("100.01")}, "100"),
        ({"procent": Decimal("9.125")}, "więcej niż 2 miejsca"),
        ({"data_do": date(2025, 12, 31)}, "Data do"),
        ({"aneks_ref": "  "}, "aneks"),
        ({"typ_polisy": "stara"}, "Typ polisy"),
        ({"ofwca_id": 999}, "Nie ma takiej osoby"),
        ({"produkt_id": 999}, "Nie ma takiego produktu"),
    ],
)
def test_dodaj_zle_dane_value_error(baza_seed, zmiany, komunikat):
    with pytest.raises(ValueError, match=komunikat):
        dodaj_stawke(baza_seed, _dane(baza_seed, **zmiany))


def test_dodaj_tylko_dla_rodzaju_ofwca(baza_seed):
    szefowa = _osoba(baza_seed, "Właścicielka Demo")
    with pytest.raises(ValueError, match="tylko osoby z rodzajem ofwca"):
        dodaj_stawke(baza_seed, _dane(baza_seed, ofwca_id=szefowa.id))


# ---------- nakladanie sie stawek ----------


def test_nakladajaca_sie_stawka_blad_z_aneksem(baza_seed):
    # Jan ma SM 20% od 2026-01-01 bez konca (ANEKS-TEST-1)
    dane = _dane(
        baza_seed,
        ofwca_id=_osoba(baza_seed, "Jan Testowy").id,
        data_od=date(2026, 6, 1),
    )
    with pytest.raises(ValueError, match="nakłada się") as blad:
        dodaj_stawke(baza_seed, dane)
    assert "ANEKS-TEST-1" in str(blad.value)


def test_kolejny_aneks_po_zamknieciu_starego_ok(baza_seed):
    jan = _osoba(baza_seed, "Jan Testowy")
    stara = _stawka(baza_seed, "ANEKS-TEST-1", produkt_id=_produkt(baza_seed, "SM").id)
    zmien_stawke(
        baza_seed,
        stara,
        _dane(
            baza_seed,
            ofwca_id=jan.id,
            procent=Decimal("20"),
            data_od=stara.data_od,
            data_do=date(2026, 5, 31),
            aneks_ref="ANEKS-TEST-1",
        ),
    )

    nowa = dodaj_stawke(baza_seed, _dane(baza_seed, ofwca_id=jan.id, data_od=date(2026, 6, 1)))

    assert nowa.data_od == date(2026, 6, 1)


def test_rozne_ac_nie_nakladaja_sie(baza_seed):
    # Jan ma CP UNIQA bez AC (9%) i z AC (13%) – to nie jest nakladanie
    jan = _osoba(baza_seed, "Jan Testowy")
    cp = _produkt(baza_seed, "CP UNIQA")
    stawka = _stawka(baza_seed, "ANEKS-TEST-1", produkt_id=cp.id, czy_ac=True)

    zmien_stawke(
        baza_seed,
        stawka,
        _dane(baza_seed, ofwca_id=jan.id, produkt_id=cp.id, czy_ac=True, procent=Decimal("14")),
    )

    assert stawka.procent_setne == 1400


def test_dowolne_ac_naklada_sie_z_konkretnym(baza_seed):
    jan = _osoba(baza_seed, "Jan Testowy")
    cp = _produkt(baza_seed, "CP UNIQA")
    with pytest.raises(ValueError, match="nakłada się"):
        dodaj_stawke(
            baza_seed,
            _dane(baza_seed, ofwca_id=jan.id, produkt_id=cp.id, czy_ac=None, data_od=date(2027, 1, 1)),
        )


def test_przedzialy_rozlaczne_nie_nakladaja_sie(baza_seed):
    # Jan: SM 18% w 2025 (ANEKS-TEST-0) i 20% od 2026; dokladamy 2024
    jan = _osoba(baza_seed, "Jan Testowy")
    nowa = dodaj_stawke(
        baza_seed,
        _dane(baza_seed, ofwca_id=jan.id, data_od=date(2024, 1, 1), data_do=date(2024, 12, 31)),
    )
    assert nowa.data_do == date(2024, 12, 31)


def test_przedzial_styka_sie_jednym_dniem_to_nakladanie(baza_seed):
    jan = _osoba(baza_seed, "Jan Testowy")
    with pytest.raises(ValueError, match="nakłada się"):
        dodaj_stawke(
            baza_seed,
            _dane(baza_seed, ofwca_id=jan.id, data_od=date(2024, 1, 1), data_do=date(2025, 1, 1)),
        )


# ---------- zmien_stawke / usun_stawke ----------


def test_zmien_stawke_nie_naklada_sie_sama_ze_soba(baza_seed):
    jan = _osoba(baza_seed, "Jan Testowy")
    stawka = _stawka(baza_seed, "ANEKS-TEST-0")

    zmien_stawke(
        baza_seed,
        stawka,
        _dane(
            baza_seed,
            ofwca_id=jan.id,
            procent=Decimal("18.5"),
            data_od=stawka.data_od,
            data_do=stawka.data_do,
            aneks_ref="ANEKS-TEST-0-POPRAWKA",
        ),
    )
    baza_seed.commit()

    z_bazy = baza_seed.get(StawkaTable, stawka.id)
    assert z_bazy.procent_setne == 1850
    assert z_bazy.aneks_ref == "ANEKS-TEST-0-POPRAWKA"


def test_zmien_zle_dane_nic_nie_zmienia(baza_seed):
    stawka = _stawka(baza_seed, "ANEKS-TEST-0")
    with pytest.raises(ValueError):
        zmien_stawke(baza_seed, stawka, _dane(baza_seed, procent=Decimal("0")))

    assert stawka.procent_setne == 1800


def test_usun_stawke(baza_seed):
    stawka = _stawka(baza_seed, "ANEKS-TEST-0")
    id_ = stawka.id

    usun_stawke(baza_seed, stawka)
    baza_seed.commit()

    assert baza_seed.get(StawkaTable, id_) is None
