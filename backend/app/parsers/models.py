from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class ParsedTransaction:
    """Pojedyncza transkacja z raportu TU."""

    nr_polisy: str
    kod_produktu: str
    ofwca_alias: str
    data_sprzedazy: date | None
    typ_polisy: str | None
    czy_korekta: bool
    czy_ac: bool
    podstawa: Decimal
    prowizja_tu: Decimal



@dataclass(frozen=True)
class ReportSummary:
    """Podsumowanie raportu TU: okres i suma kontrolna"""

    okres: date
    suma_kontrolna: Decimal | None

@dataclass(frozen=True)
class ParsedReport:
    """Podsumowanie raportu i wszystkie transakcje"""
    summary: ReportSummary
    transactions: list[ParsedTransaction]
