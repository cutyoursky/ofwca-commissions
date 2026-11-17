from pathlib import Path

import pandas as pd


def read_sheet(path: Path) -> pd.DataFrame:
    """Odczyt kolumn z pliku prowizyjnego"""

    df = pd.read_excel(path, sheet_name="Plik prowizyjny", header=1)
    df.columns = df.columns.str.strip()

    return df
