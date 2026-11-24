from decimal import Decimal

from app.services.rozliczenie import sumy_per_ofwca


def test_suma_jana_369(transactions, stawki):
    wynik = sumy_per_ofwca(transactions, stawki, {"Właścicielka Demo"})
    assert wynik["Jan Testowy"] == Decimal("369.00")

def test_wlascicielka_pominieta(transactions, stawki):
    wynik = sumy_per_ofwca(transactions, stawki, {"Właścicielka Demo"})
    assert "Właścicielka Demo" not in wynik

def test_suma_anna_234_50(transactions, stawki):
    wynik = sumy_per_ofwca(transactions, stawki, {"Właścicielka Demo"})
    assert wynik["Anna Przykładowa"] == Decimal("234.50")
