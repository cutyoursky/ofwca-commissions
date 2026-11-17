from pathlib import Path

from backend.app.parsers.uniqa_panel import read_sheet

FIXTURE = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"


def test_read_sheet_returns_7_rows_and_32_columns():
    df = read_sheet(FIXTURE)
    assert df.shape == (7, 32)


def test_read_sheet_strips_column_names():
    df = read_sheet(FIXTURE)
    assert all(column == column.strip() for column in df.columns)
