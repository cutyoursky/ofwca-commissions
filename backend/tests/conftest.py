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
