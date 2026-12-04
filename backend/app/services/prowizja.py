from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.parsers.models import ParsedTransaction
from app.services.stawki import Stawka


class ProblemStawki(ValueError):
    """Nie da sie wybrac stawki; `problem` = kod dla ekranu Do wyjasnienia."""

    problem: str


class BrakDaty(ProblemStawki):
    problem = "brak_daty"


class BrakStawki(ProblemStawki):
    problem = "brak_stawki"


class KilkaStawek(ProblemStawki):
    problem = "kilka_stawek"


def _pasuje(tx: ParsedTransaction, s: Stawka, data: date) -> bool:
    """Czy jedna stawka pasuje do jednej transakcji."""
    return (
        s.ofwca_alias == tx.ofwca_alias
        and s.kod_produktu == tx.kod_produktu
        and (s.typ_polisy is None or s.typ_polisy == tx.typ_polisy)
        and (s.czy_ac is None or s.czy_ac == tx.czy_ac)
        and s.data_od <= data
        and (s.data_do is None or data <= s.data_do)
    )


def wybierz_stawke(tx, stawki: list[Stawka]) -> Stawka:
    data = tx.data_sprzedazy
    if data is None:
        raise BrakDaty(f"Brak daty sprzedaży dla polisy {tx.nr_polisy}")

    matched_stawki = [s for s in stawki if _pasuje(tx, s, data)]

    if len(matched_stawki) == 0:
        raise BrakStawki(f"Brak stawki dla polisy {tx.nr_polisy}")

    if len(matched_stawki) > 1:
        aneks_ref_list = [s.aneks_ref for s in matched_stawki]
        aneks_refs = ", ".join(aneks_ref_list)
        raise KilkaStawek(f"Więcej niż jedna stawka dla polisy {tx.nr_polisy}, aneksy: {aneks_refs}")

    return matched_stawki[0]

def oblicz_prowizje(podstawa: Decimal, procent: Decimal) -> Decimal:
    """Prowizja OFWCA zaokrąglona do grosza"""
    prowizja = podstawa * procent / 100
    return prowizja.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
