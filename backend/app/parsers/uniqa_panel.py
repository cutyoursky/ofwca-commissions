from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd

from app.parsers.models import ReportSummary

DATE_COL = 4  # E1: "za MM/RRRR"
SUM_COL = 7  # H1: "000.00"
SHEET_NAME = "Plik prowizyjny"
OKRES_FORMAT = "za %m/%Y"


def read_sheet(path: Path) -> pd.DataFrame:
    """Odczyt arkusza z transkacjami"""

    df = pd.read_excel(path, sheet_name=SHEET_NAME, header=1)
    df.columns = df.columns.str.strip()

    return df


def read_summary(path: Path) -> ReportSummary:
    """Wczytanie okresu i sumy kontrolnej z pliku prowizyjnego"""
    df = pd.read_excel(path, sheet_name=SHEET_NAME, header=None, nrows=1)
    report_date_in_file = str(df.iloc[0, DATE_COL]).strip()
    report_date = datetime.strptime(report_date_in_file, OKRES_FORMAT).date()

    control_sum = Decimal(str(df.iloc[0, SUM_COL]))

    return ReportSummary(okres=report_date, suma_kontrolna=control_sum)
