from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from openpyxl import Workbook

HEADERS = [
    "Lp",
    "Numer RAU",
    "OFWCA SOSS_ID",
    "OFWCA",
    "ID Ofwca",
    "Nazwisko i Imie Klienta",
    "Numer Polisy",
    "Prowizja TOTAL",
    "Prow HP/ML/SM/FP/TI/TK/OC/STP CP",
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP",
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP",
    "Prowizja AC",
    " %Prowizji AC",
    "Inkaso AC",
    "Prowizja RID",
    "%Prowizji RID",
    "Inkaso RID",
    "Data opłacenia",
    "Data zawarcia polisy",
    "Kwota calkowita za polise",
    "Ilosc rat",
    "Wznowienie",
    "Rodzaj Polisy",
    "AC",
    "NNW",
    "ASS",
    "ID AGENTA",
    "ID SOSS",
    "Agent Name",
    " Nr polisy biznesowy",
    " Pakiet prowizyjny",
    "Uwagi",
]

assert len(HEADERS) == 32, "zła liczba nagłówków"


def commission(inkaso, percent) -> Decimal:
    inkaso_dec = Decimal(str(inkaso))
    percent_dec = Decimal(str(percent))
    prowizja = inkaso_dec * percent_dec / 100
    return prowizja.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def add_commissions(row) -> Any:
    row["Prow HP/ML/SM/FP/TI/TK/OC/STP CP"] = commission(
        row["Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP"],
        row["%Prow HP/ML/SM/FP/TI/TK/OC/STP CP"],
    )
    row["Prowizja AC"] = commission(
        row["Inkaso AC"],
        row[" %Prowizji AC"],
    )
    row["Prowizja RID"] = commission(
        row["Inkaso RID"],
        row["%Prowizji RID"],
    )
    row["Prowizja TOTAL"] = (
        row["Prow HP/ML/SM/FP/TI/TK/OC/STP CP"]
        + row["Prowizja AC"]
        + row["Prowizja RID"]
    )
    return row


wb = Workbook()
ws = wb.active
assert ws is not None
ws.title = "Plik prowizyjny"

ws["B1"] = "Plik prowizyjny za miesiąc: "
ws["E1"] = "za 08/2026"
ws["G1"] = "Do Wypłaty"

ws.append(HEADERS)

BASE_ROW: dict[str, Any] = {h: 0 for h in HEADERS}
BASE_ROW["Numer RAU"] = "RAU-TEST"
BASE_ROW["ID AGENTA"] = 7001
BASE_ROW["ID SOSS"] = 7002
BASE_ROW["Agent Name"] = "Agencja Demo"
BASE_ROW["Ilosc rat"] = 1
BASE_ROW["Nazwisko i Imie Klienta"] = None
BASE_ROW[" Pakiet prowizyjny"] = None
BASE_ROW["Uwagi"] = None

row_1 = {
    **BASE_ROW,
    "Lp": 1,
    "OFWCA": "Jan Testowy",
    "OFWCA SOSS_ID": 1001,
    "ID Ofwca": 501,
    "Numer Polisy": 900000001,
    "Rodzaj Polisy": "CP UNIQA",
    "Wznowienie": 1,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": 1000,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 11,
    "Kwota calkowita za polise": 1000,
    "Data opłacenia": date(2026, 8, 17),
    "Data zawarcia polisy": date(2026, 8, 3),
}

row_2 = {
    **BASE_ROW,
    "Lp": 2,
    "OFWCA": "Anna Przykładowa",
    "OFWCA SOSS_ID": 1002,
    "ID Ofwca": 502,
    "Numer Polisy": 900000002,
    "Rodzaj Polisy": "CP UNIQA",
    "Wznowienie": 0,
    "AC": 1,
    "NNW": 1,
    "ASS": 1,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": 600,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 11,
    "Inkaso AC": 800,
    " %Prowizji AC": 17,
    "Inkaso RID": 400,
    "%Prowizji RID": 20,
    "Kwota calkowita za polise": 1800,
    "Data opłacenia": date(2026, 8, 31),
    "Data zawarcia polisy": date(2026, 8, 21),
}

row_3 = {
    **BASE_ROW,
    "Lp": 3,
    "OFWCA": "Anna Przykładowa",
    "OFWCA SOSS_ID": 1002,
    "ID Ofwca": 502,
    "Numer Polisy": 900000003,
    "Rodzaj Polisy": "CP PEVNO",
    "Wznowienie": 1,
    "NNW": 1,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": 5.43,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 10,
    "Inkaso RID": 0.10,
    "%Prowizji RID": 10,
    "Ilosc rat": 2,
    " Pakiet prowizyjny": "Pakiet II",
    "Kwota calkowita za polise": 5.53,
    "Data opłacenia": date(2026, 8, 29),
    "Data zawarcia polisy": date(2026, 8, 2),
}

row_4 = {
    **BASE_ROW,
    "Lp": 4,
    "OFWCA": "Jan Testowy",
    "OFWCA SOSS_ID": 1001,
    "ID Ofwca": 501,
    "Numer Polisy": 900000004,
    "Rodzaj Polisy": "SM",
    "Wznowienie": 1,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": 810,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 27,
    "Kwota calkowita za polise": 810,
    "Data opłacenia": date(2026, 8, 8),
    "Data zawarcia polisy": date(2026, 7, 14),
}

row_5 = {
    **BASE_ROW,
    "Lp": 5,
    "OFWCA": "Jan Testowy",
    "OFWCA SOSS_ID": 1001,
    "ID Ofwca": 501,
    "Numer Polisy": 900000001,
    "Rodzaj Polisy": "CP UNIQA",
    "Wznowienie": 1,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": -200,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 11,
    "Kwota calkowita za polise": -200,
    "Data opłacenia": date(2026, 8, 20),
    "Data zawarcia polisy": date(2026, 8, 3),
}

row_6 = {
    **BASE_ROW,
    "Lp": 6,
    "OFWCA": "Właścicielka Demo",
    "OFWCA SOSS_ID": 1003,
    "ID Ofwca": 503,
    "Numer Polisy": 900000006,
    "Rodzaj Polisy": "CP UNIQA",
    "Wznowienie": 0,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": 500,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 11,
    "Kwota calkowita za polise": 500,
    "Data opłacenia": date(2026, 8, 12),
    "Data zawarcia polisy": date(2026, 8, 11),
}

row_7 = {
    **BASE_ROW,
    "Lp": 7,
    "OFWCA": "Jan Testowy",
    "OFWCA SOSS_ID": 1001,
    "ID Ofwca": 501,
    "Numer Polisy": 900000007,
    "Rodzaj Polisy": "CP UNIQA",
    "Wznowienie": 1,
    "Inkaso HP/ML/SM/FP/TI/TK/OC/STP CP": 1500,
    "%Prow HP/ML/SM/FP/TI/TK/OC/STP CP": 11,
    "Kwota calkowita za polise": 1500,
    "Data opłacenia": date(2026, 8, 5),
    "Data zawarcia polisy": date(2026, 8, 14),
}

row_1 = add_commissions(row_1)
row_2 = add_commissions(row_2)
row_3 = add_commissions(row_3)
row_4 = add_commissions(row_4)
row_5 = add_commissions(row_5)
row_6 = add_commissions(row_6)
row_7 = add_commissions(row_7)


ROWS = [row_1, row_2, row_3, row_4, row_5, row_6, row_7]

for row in ROWS:
    row = add_commissions(row)
    ws.append([row.get(h) for h in HEADERS])

ws["H1"] = float(sum(row["Prowizja TOTAL"] for row in ROWS)) - 1e-12

directory = Path(__file__).parent

final_path = directory / "uniqa_panel_agenta_sample.xlsx"

wb.save(final_path)
