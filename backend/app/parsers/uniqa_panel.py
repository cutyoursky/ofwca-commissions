from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

from app.parsers.models import ParsedReport, ParsedTransaction, ReportSummary

DATE_COL = 4  # E1: "za MM/RRRR"
SUM_COL = 7  # H1: "000.00"
SHEET_NAME = "Plik prowizyjny"
DATE_FORMAT = "za %m/%Y"

COL_NR_POLISY = "Numer Polisy"
COL_RODZAJ_POLISY = "Rodzaj Polisy"
COL_OFWCA_ALIAS = "OFWCA"
COL_DATA_SPRZEDAZY = "Data opłacenia"
COL_TYP_POLISY = "Wznowienie"
COL_INKASO_HP = "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP"
COL_INKASO_AC = "Inkaso AC"
COL_INKASO_RID = "Inkaso RID"
COL_PROWIZJA_TOTAL = "Prowizja TOTAL"
COL_AC = "AC"

REQUIRED_COLUMNS = (
    COL_NR_POLISY,
    COL_RODZAJ_POLISY,
    COL_OFWCA_ALIAS,
    COL_DATA_SPRZEDAZY,
    COL_TYP_POLISY,
    COL_INKASO_HP,
    COL_INKASO_AC,
    COL_INKASO_RID,
    COL_PROWIZJA_TOTAL,
    COL_AC
)


def _to_decimal(value) -> Decimal:
    """Zmiana wartości z komórki w Decimal"""

    return Decimal(str(value)) if not pd.isna(value) else Decimal(0)


def read_sheet(path: Path) -> pd.DataFrame:
    """Odczyt arkusza z transkacjami"""

    df = pd.read_excel(path, sheet_name=SHEET_NAME, header=1)
    df.columns = df.columns.str.strip()

    brakujace = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if brakujace:
        raise ValueError(
            f"Brak kolumn: {', '.join(brakujace)} - to nie jest raport UNIQA Panel Agenta?"
        )

    return df


def read_summary(path: Path) -> ReportSummary:
    """Wczytanie okresu i sumy kontrolnej z pliku prowizyjnego"""
    df = pd.read_excel(path, sheet_name=SHEET_NAME, header=None, nrows=1)
    report_date_in_file = str(df.iloc[0, DATE_COL]).strip()
    report_date = datetime.strptime(report_date_in_file, DATE_FORMAT).date()

    sum = Decimal(str(df.iloc[0, SUM_COL]))
    control_sum = sum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return ReportSummary(okres=report_date, suma_kontrolna=control_sum)


def _row_to_transaction(row: pd.Series) -> ParsedTransaction:
    """Mapowanie wiersza z pliku na ParsedTransaction"""
    nr_polisy = str(row[COL_NR_POLISY]).strip()
    kod_produktu = str(row[COL_RODZAJ_POLISY]).strip()
    ofwca_alias = str(row[COL_OFWCA_ALIAS]).strip()

    oplacenie = row[COL_DATA_SPRZEDAZY]

    data_sprzedazy = oplacenie.date() if not pd.isna(oplacenie) else None
    typ_polisy = "wznowienie" if row[COL_TYP_POLISY] == 1 else "nowa"
    podstawa = (
        _to_decimal(row[COL_INKASO_HP])
        + _to_decimal(row[COL_INKASO_AC])
        + _to_decimal(row[COL_INKASO_RID])
    )
    czy_korekta = podstawa < 0
    prowizja_tu = _to_decimal(row[COL_PROWIZJA_TOTAL])
    czy_ac = bool(row[COL_AC] == 1)
    return ParsedTransaction(
        nr_polisy=nr_polisy,
        kod_produktu=kod_produktu,
        ofwca_alias=ofwca_alias,
        data_sprzedazy=data_sprzedazy,
        typ_polisy=typ_polisy,
        podstawa=podstawa,
        czy_korekta=czy_korekta,
        prowizja_tu=prowizja_tu,
        czy_ac=czy_ac
    )


def parse(path: Path) -> ParsedReport:
    """Parsuje raport UNIQA Panel Agenta: podsumowanie + transakcje"""
    df = read_sheet(path)
    summary = read_summary(path)
    transactions = [_row_to_transaction(row) for _, row in df.iterrows()]

    return ParsedReport(summary=summary, transactions=transactions)
