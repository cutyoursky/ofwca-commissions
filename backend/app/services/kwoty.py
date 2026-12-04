from decimal import Decimal

def na_grosze(kwota: Decimal) -> int:
    grosze = kwota*100
    if grosze != grosze.to_integral_value():
        raise ValueError(f"Kwota {grosze} ma ułamek grosza")
    return int(grosze)
