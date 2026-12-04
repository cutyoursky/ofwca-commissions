from decimal import Decimal
from app.services.kwoty import na_grosze, na_zlote
import pytest

def test_na_grosze_zwykla_kwota():
    assert na_grosze(Decimal("12.34")) == 1234

def test_na_grosze_ulamek_grosza_blad():
    with pytest.raises(ValueError):
        na_grosze(Decimal("12.345"))

def test_na_grosze_korekta_ujemna():
    assert na_grosze(Decimal("-18.00")) == -1800


def test_na_zlote_dwa_miejsca_po_przecinku():
    wynik = na_zlote(90000)
    assert wynik == Decimal("900")
    assert str(wynik) == "900.00"


def test_na_zlote_grosze_i_minus():
    assert str(na_zlote(-1805)) == "-18.05"


def test_na_zlote_odwrotnosc_na_grosze():
    assert na_grosze(na_zlote(80925)) == 80925
