from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from app.services.stawki import Stawka, load_stawki

FIXTURE = Path(__file__).parent / "fixtures" / "stawki_sample.csv"


@pytest.fixture
def stawki() -> list[Stawka]:
    return load_stawki(FIXTURE)


def test_load_stawki_returns_5_rates():
    assert len(load_stawki(FIXTURE)) == 5


def test_czy_ac_0_is_false(stawki):
    assert stawki[0].czy_ac is False


def test_czy_ac_1_is_true(stawki):
    assert stawki[1].czy_ac is True


def test_czy_ac_is_empty(stawki):
    assert stawki[2].czy_ac is None


def test_procent_is_a_number(stawki):
    assert stawki[0].procent == Decimal("9")


def test_data_do_is_empty(stawki):
    assert stawki[0].data_do is None


def test_data_do_is_not_empty(stawki):
    assert stawki[4].data_do == date(2025, 12, 31)


def test_typ_polisy_is_empty(stawki):
    assert stawki[0].typ_polisy is None
