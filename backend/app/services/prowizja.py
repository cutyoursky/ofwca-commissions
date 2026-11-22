from datetime import date

from app.parsers.models import ParsedTransaction
from app.services.stawki import Stawka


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
        raise ValueError(f"Brak daty sprzedaży dla polisy {tx.nr_polisy}")

    for s in stawki:
        if _pasuje(tx, s, data):
            return s
    raise ValueError(f"Brak stawki dla polisy {tx.nr_polisy}")
