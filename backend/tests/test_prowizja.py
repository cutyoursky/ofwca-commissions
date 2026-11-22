from datetime import date
from decimal import Decimal

from app.parsers.models import ParsedTransaction

BASE_TX = ParsedTransaction(
    nr_polisy="900000001",
    kod_produktu="CP UNIQA",
    ofwca_alias="Jan Testowy",
    data_sprzedazy=date(2026, 8, 17),
    typ_polisy="wznowienie",
    czy_korekta=False,
    czy_ac=False,
    podstawa=Decimal("1000"),
    prowizja_tu=Decimal("110.00"),
)
