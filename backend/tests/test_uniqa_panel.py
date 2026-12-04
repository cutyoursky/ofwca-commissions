from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.parsers.uniqa_panel import (
    REQUIRED_COLUMNS,
    _row_to_transaction,
    _to_decimal,
    parse,
    read_sheet,
    read_summary,
)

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


def test_fixture_has_all_required_columns():
    df = read_sheet(FIXTURE)
    assert all(column in df.columns for column in REQUIRED_COLUMNS)


def test_to_decimal_empty_cell_is_zero():
    assert _to_decimal(float("nan")) == Decimal(0)


def test_to_decimal_keeps_exact_cents():
    assert _to_decimal(0.55) == Decimal("0.55")


def test_row_to_transaction_first_row():
    df_row = read_sheet(FIXTURE).iloc[0]
    parsed_transaction = _row_to_transaction(df_row)
    assert parsed_transaction.kod_produktu == "CP UNIQA"
    assert parsed_transaction.typ_polisy == "wznowienie"
    assert parsed_transaction.czy_korekta is False
    assert parsed_transaction.prowizja_tu == Decimal(110)


def test_parse_returns_7_transactions():
    assert len(parse(FIXTURE).transactions) == 7


def test_parse_transactions_sum_equals_control_sum():
    report = parse(FIXTURE)
    assert (
        sum(
            (transaction.prowizja_tu for transaction in report.transactions), Decimal(0)
        )
        == report.summary.suma_kontrolna
    )


def test_correction_is_negative_and_flagged(transactions):
    correction = transactions[4].czy_korekta
    base = transactions[4].podstawa
    commission = transactions[4].prowizja_tu
    assert correction is True
    assert base < 0
    assert commission == Decimal(-22)


def test_correction_has_same_policy_as_original(transactions):
    assert transactions[0].nr_polisy == transactions[4].nr_polisy


def test_pevno_keeps_exact_cents(transactions):
    t = transactions[2]
    assert t.kod_produktu == "CP PEVNO"
    assert t.prowizja_tu == Decimal("0.55")


def test_sale_date_is_payment_date(transactions):
    assert transactions[6].data_sprzedazy is not None
    assert transactions[6].data_sprzedazy.month == 8


def test_row2_czy_ac_true(transactions):
    assert transactions[1].czy_ac is True


def test_row1_czy_ac_false(transactions):
    assert transactions[0].czy_ac is False


def _bez_kolumny(tmp_path: Path, naglowek: str) -> Path:
    """Kopia fixture bez jednej kolumny (naglowki sa w wierszu 2)."""
    from openpyxl import load_workbook

    wb = load_workbook(FIXTURE)
    ws = wb["Plik prowizyjny"]
    nr = next(c.column for c in ws[2] if c.value and str(c.value).strip() == naglowek)
    ws.delete_cols(nr)
    wynik = tmp_path / "bez_kolumny.xlsx"
    wb.save(wynik)
    return wynik


def test_parse_brak_wymaganej_kolumny_value_error_z_nazwa(tmp_path):
    plik = _bez_kolumny(tmp_path, "Inkaso AC")

    with pytest.raises(ValueError, match="Brak kolumn: Inkaso AC"):
        parse(plik)
