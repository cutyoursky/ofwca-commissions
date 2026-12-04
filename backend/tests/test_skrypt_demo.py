from datetime import date
from decimal import Decimal

from app.db import make_engine
from app.services.podsumowanie import podsumowanie_okresu
from app.tables import ImportBatch, Ofwca, StawkaTable, Transakcja
from scripts import demo
from sqlalchemy import select
from sqlalchemy.orm import Session


def test_demo_baza_z_syntetycznych_fixture(tmp_path):
    url = f"sqlite:///{(tmp_path / 'demo.db').as_posix()}"

    demo.przygotuj_baze(url)

    engine = make_engine(url)
    with Session(engine) as s:
        uniqa = s.scalars(select(ImportBatch).where(ImportBatch.okres == date(2026, 8, 1))).one()
        assert uniqa.towarzystwo.nazwa == "UNIQA"
        assert uniqa.suma_kontrolna_grosze == 80925
        assert len(s.scalars(select(Transakcja)).all()) == 7 + 6
        assert {o.imie_nazwisko for o in s.scalars(select(Ofwca))} >= {"Jan Testowy"}
        assert s.scalars(select(StawkaTable)).first() is not None
    engine.dispose()


def test_demo_od_nowa_przy_kazdym_uruchomieniu(tmp_path):
    url = f"sqlite:///{(tmp_path / 'demo.db').as_posix()}"

    demo.przygotuj_baze(url)
    demo.przygotuj_baze(url)

    engine = make_engine(url)
    with Session(engine) as s:
        assert len(s.scalars(select(ImportBatch)).all()) == 2
    engine.dispose()


def test_demo_rozliczenie_pzu_za_wrzesien(tmp_path):
    url = f"sqlite:///{(tmp_path / 'demo.db').as_posix()}"

    demo.przygotuj_baze(url)

    engine = make_engine(url)
    with Session(engine) as s:
        wynik = podsumowanie_okresu(s, date(2026, 9, 1))
        assert wynik.prowizja_tu == Decimal("504.66")
        # Jan: 1200 x 8% + 2500,50 x 10% + 80 x 10%; Anna: 150 x 20% - 400 x 6%
        assert {r.ofwca_nazwa: r.kwota for r in wynik.rozliczenia} == {
            "Anna Przykładowa": Decimal("6.00"),
            "Jan Testowy": Decimal("354.05"),
        }  # wlascicielka (WDEMO) bez noty
        assert wynik.marza == Decimal("144.61")
    engine.dispose()
