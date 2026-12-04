from pathlib import Path

import app.tables
import pytest
from app.db import Base, make_engine
from app.parsers.models import ParsedTransaction
from app.parsers.uniqa_panel import parse
from app.services.seed import seed_osoby, seed_stawki
from app.services.stawki import Stawka, load_stawki
from sqlalchemy.orm import Session

FIXTURE = Path(__file__).parent / "fixtures" / "stawki_sample.csv"

UNIQA_FIXTURE = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"
OSOBY_FIXTURE = Path(__file__).parent / "fixtures" / "osoby_sample.csv"


@pytest.fixture
def stawki() -> list[Stawka]:
    return load_stawki(FIXTURE)


@pytest.fixture
def transactions() -> list[ParsedTransaction]:
    return parse(UNIQA_FIXTURE).transactions


@pytest.fixture
def session():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    engine.dispose()


@pytest.fixture
def baza_seed(session):
    seed_osoby(session, OSOBY_FIXTURE)
    seed_stawki(session, FIXTURE, "UNIQA")
    session.commit()
    return session

@pytest.fixture
def uniqa_plik():
    return UNIQA_FIXTURE

@pytest.fixture
def baza_osoby(session):
    seed_osoby(session, OSOBY_FIXTURE)
    session.commit()
    return session


@pytest.fixture
def baza_url(tmp_path, monkeypatch):
    """Baza w pliku tymczasowym z osobami i stawkami z fixture; zmienne srodowiska jak w .env."""
    url = f"sqlite:///{(tmp_path / 'app.db').as_posix()}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        seed_osoby(s, OSOBY_FIXTURE)
        seed_stawki(s, FIXTURE, "UNIQA")
        s.commit()
    engine.dispose()

    monkeypatch.setenv("DATA_DIR", str(UNIQA_FIXTURE.parent))
    monkeypatch.setenv("DATABASE_URL", url)
    return url


@pytest.fixture
def api(baza_url):
    """Klient HTTP do aplikacji FastAPI podpietej do bazy testowej z seedem."""
    from app.api.main import create_app
    from fastapi.testclient import TestClient

    with TestClient(create_app(baza_url)) as klient:
        yield klient
