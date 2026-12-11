"""Parser raportu PZU "Biezaca prowizja nalezna" (eksport z Everest)."""

import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

from app.parsers.models import ParsedReport, ParsedTransaction, ReportSummary

COL_DATA_SPRZEDAZY = "Data"
COL_POLISA = "Polisa"
COL_UMOWA = "Umowa"
COL_INKASO = "Kwota inkaso"
COL_PROWIZJA = "Kwota prowizji"
COL_TYP_POLISY = "Typ polisy"
COL_OFWCA_ALIAS = "Użytkownik prowizyjny"
COL_NAGLOWEK = "Numer transakcji"  # po nim rozpoznajemy wiersz naglowkow

REQUIRED_COLUMNS = (
    COL_DATA_SPRZEDAZY,
    COL_POLISA,
    COL_UMOWA,
    COL_INKASO,
    COL_PROWIZJA,
    COL_TYP_POLISY,
    COL_OFWCA_ALIAS,
    COL_NAGLOWEK,
)

PODSUMOWANIE = "Podsumowanie:"
OKRES_RE = re.compile(r"Okres rozliczeniowy:\s*(\d{4})-(\d{2})")
GROSZ = Decimal("0.01")
NIE_PZU = "to nie jest raport PZU „Bieżąca prowizja należna”?"


def _pusta(value) -> bool:
    return value is None or (not isinstance(value, str) and pd.isna(value)) or str(value).strip() == ""


def _na_decimal(value) -> Decimal:
    """Kwota z komorki: liczba albo tekst w formacie polskim ('6 113,00', '-400,00').

    Zawsze zaokraglona do grosza: komorka z formula (np. SUMA w "Podsumowanie:") ma w pliku
    wynik jako float z szumem (292.84000000000015).
    """
    if _pusta(value):
        return Decimal(0)
    if isinstance(value, (int, float)):
        kwota = Decimal(str(value))
    else:
        tekst = str(value).strip().replace("\xa0", "").replace(" ", "").replace(",", ".")
        try:
            kwota = Decimal(tekst)
        except InvalidOperation:
            raise ValueError(f"Nieprawidłowa kwota w raporcie PZU: {value!r}") from None
    return kwota.quantize(GROSZ, rounding=ROUND_HALF_UP)


def _na_date(value) -> date | None:
    """Data z komorki: data Excela albo tekst 'RRRR-MM-DD' / 'DD.MM.RRRR'."""
    if _pusta(value):
        return None
    if isinstance(value, datetime):  # takze pd.Timestamp
        return value.date()
    if isinstance(value, date):
        return value
    tekst = str(value).strip()
    for format_daty in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(tekst[:10], format_daty).date()
        except ValueError:
            pass
    raise ValueError(f"Nieprawidłowa data w raporcie PZU: {value!r}")


def _typ_polisy(value) -> str | None:
    """'Nowy biznes' -> nowa, 'Wznowienie aktywne/pasywne' -> wznowienie; inne -> blad."""
    if _pusta(value):
        return None
    tekst = str(value).strip()
    if tekst == "Nowy biznes":
        return "nowa"
    if tekst.startswith("Wznowienie"):
        return "wznowienie"
    raise ValueError(f"Nieznany typ polisy w raporcie PZU: {tekst}")


def _tekst(value) -> str:
    return "" if _pusta(value) else str(value).strip()


def _wiersz_naglowkow(arkusz: pd.DataFrame) -> int:
    for i, wiersz in arkusz.iterrows():
        if any(_tekst(v) == COL_NAGLOWEK for v in wiersz):
            return int(i)
    raise ValueError(f"Brak wiersza nagłówków („{COL_NAGLOWEK}”) - {NIE_PZU}")


def _okres(nad_tabela: pd.DataFrame) -> date:
    for wiersz in nad_tabela.itertuples(index=False):
        for v in wiersz:
            trafienie = OKRES_RE.search(_tekst(v))
            if trafienie:
                return date(int(trafienie[1]), int(trafienie[2]), 1)
    raise ValueError("Brak „Okres rozliczeniowy: RRRR-MM” w parametrach raportu PZU")


def _transakcja(wiersz: pd.Series) -> ParsedTransaction:
    umowa = _tekst(wiersz[COL_UMOWA])
    podstawa = _na_decimal(wiersz[COL_INKASO])
    return ParsedTransaction(
        nr_polisy=_tekst(wiersz[COL_POLISA]),
        kod_produktu=umowa,
        ofwca_alias=_tekst(wiersz[COL_OFWCA_ALIAS]),
        data_sprzedazy=_na_date(wiersz[COL_DATA_SPRZEDAZY]),
        typ_polisy=_typ_polisy(wiersz[COL_TYP_POLISY]),
        czy_korekta=podstawa < 0,
        czy_ac=re.search(r"\bAC\b", umowa) is not None,
        podstawa=podstawa,
        prowizja_tu=_na_decimal(wiersz[COL_PROWIZJA]),
    )


def parse(path: Path) -> ParsedReport:
    """Parsuje raport PZU: okres z parametrow, transakcje, suma z wiersza 'Podsumowanie:'."""
    arkusz = pd.read_excel(path, sheet_name=0, header=None, dtype=object)
    nr_naglowka = _wiersz_naglowkow(arkusz)

    naglowki = [_tekst(v) for v in arkusz.iloc[nr_naglowka]]
    brakujace = [c for c in REQUIRED_COLUMNS if c not in naglowki]
    if brakujace:
        raise ValueError(f"Brak kolumn: {', '.join(brakujace)} - {NIE_PZU}")

    okres = _okres(arkusz.iloc[:nr_naglowka])

    tabela = arkusz.iloc[nr_naglowka + 1 :].copy()
    tabela.columns = naglowki
    suma_kontrolna = None
    transakcje = []
    for _, wiersz in tabela.iterrows():
        if all(_pusta(v) for v in wiersz):
            continue
        if any(_tekst(v) == PODSUMOWANIE for v in wiersz):
            suma_kontrolna = _na_decimal(wiersz[COL_PROWIZJA])
            break
        transakcje.append(_transakcja(wiersz))

    return ParsedReport(
        summary=ReportSummary(okres=okres, suma_kontrolna=suma_kontrolna),
        transactions=transakcje,
    )
