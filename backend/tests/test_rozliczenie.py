from decimal import Decimal

from app.services.rozliczenie import sumy_per_ofwca


def test_suma_jana_369(transactions, stawki):
    wynik = sumy_per_ofwca(transactions, stawki, {"Właścicielka Demo"})
    assert wynik["Jan Testowy"] == Decimal("369.00")
