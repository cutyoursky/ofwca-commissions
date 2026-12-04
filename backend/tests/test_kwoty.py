from decimal import Decimal
from app.services.kwoty import na_grosze
import pytest

def test_na_grosze_zwykla_kwota():
    assert na_grosze(Decimal("12.34")) == 1234

def test_na_grosze_ulamek_grosza_blad():
    with pytest.raises(ValueError):
        na_grosze(Decimal("12.345"))

def test_na_grosze_korekta_ujemna():
    assert na_grosze(Decimal("-18.00")) == -1800
