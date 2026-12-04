from app.db import make_engine
from app.tables import ImportBatch, Ofwca, StawkaTable, Transakcja
from scripts import demo
from sqlalchemy import select
from sqlalchemy.orm import Session


def test_demo_baza_z_syntetycznych_fixture(tmp_path):
    url = f"sqlite:///{(tmp_path / 'demo.db').as_posix()}"

    demo.przygotuj_baze(url)

    engine = make_engine(url)
    with Session(engine) as s:
        batch = s.scalars(select(ImportBatch)).one()
        assert batch.suma_kontrolna_grosze == 80925
        assert len(s.scalars(select(Transakcja)).all()) == 7
        assert {o.imie_nazwisko for o in s.scalars(select(Ofwca))} >= {"Jan Testowy"}
        assert s.scalars(select(StawkaTable)).first() is not None
    engine.dispose()


def test_demo_od_nowa_przy_kazdym_uruchomieniu(tmp_path):
    url = f"sqlite:///{(tmp_path / 'demo.db').as_posix()}"

    demo.przygotuj_baze(url)
    demo.przygotuj_baze(url)

    engine = make_engine(url)
    with Session(engine) as s:
        assert len(s.scalars(select(ImportBatch)).all()) == 1
    engine.dispose()
