from datetime import date
from decimal import Decimal
from pathlib import Path

from app.parsers.uniqa_panel import read_sheet, read_summary

FIXTURE = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"


def test_read_sheet_returns_7_rows_and_32_columns():
    df = read_sheet(FIXTURE)
    assert df.shape == (7, 32)


def test_read_sheet_strips_column_names():
    df = read_sheet(FIXTURE)
    assert all(column == column.strip() for column in df.columns)


def test_read_summary_period_is_first_day_of_month():
    df = read_summary(FIXTURE)
    assert df.okres == date(2026, 8, 1)


def test_read_summary_control_sum_is_809_25():
    df = read_summary(FIXTURE)
    assert df.suma_kontrolna == Decimal("809.25")
