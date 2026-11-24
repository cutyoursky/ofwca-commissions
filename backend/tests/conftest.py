from pathlib import Path

import pytest
from app.services.stawki import Stawka, load_stawki

FIXTURE = Path(__file__).parent / "fixtures" / "stawki_sample.csv"

TRANSACTIONS = Path(__file__).parent / "fixtures" / "stawki_sample.csv"

@pytest.fixture
def stawki() -> list[Stawka]:
    return load_stawki(FIXTURE)
