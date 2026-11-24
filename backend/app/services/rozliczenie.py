from decimal import Decimal

from app.parsers.models import ParsedTransaction
from app.services.prowizja import oblicz_prowizje, wybierz_stawke
from app.services.stawki import Stawka


def sumy_per_ofwca(
    transactions: list[ParsedTransaction], stawki: list[Stawka], aliasy_wlascicielki: set[str]
) -> dict[str, Decimal]:
    wyniki: dict[str, Decimal] = {}
    for tx in transactions:
        if tx.ofwca_alias in aliasy_wlascicielki:
            continue

        stawka = wybierz_stawke(tx, stawki)
        prowizja = oblicz_prowizje(tx.podstawa, stawka.procent)
        wyniki[tx.ofwca_alias] = wyniki.get(tx.ofwca_alias, Decimal(0)) + prowizja

    return wyniki
