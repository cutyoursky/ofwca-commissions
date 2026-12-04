from decimal import Decimal

from app.services.porownanie import Roznica, roznice, sumy_per_osoba


def test_sumy_per_osoba_dwa_aliasy_jednej_osoby_sumowane():
    wynik = sumy_per_osoba(
        {"jtestowy": Decimal("100.00"), "jt": Decimal("20.50")},
        {"jtestowy": "Jan Testowy", "jt": "Jan Testowy"},
    )
    assert wynik == {"Jan Testowy": Decimal("120.50")}


def test_sumy_per_osoba_nieznany_alias_zostaje_aliasem():
    wynik = sumy_per_osoba({"ktos": Decimal("5.00")}, {})
    assert wynik == {"ktos": Decimal("5.00")}


def test_roznice_identyczne_puste():
    a = {"Jan Testowy": Decimal("369.00")}
    assert roznice(a, dict(a)) == []


def test_roznice_inna_kwota():
    wynik = roznice(
        {"Jan Testowy": Decimal("369.00"), "Anna Przykładowa": Decimal("1.00")},
        {"Jan Testowy": Decimal("368.99"), "Anna Przykładowa": Decimal("1.00")},
    )
    assert wynik == [Roznica("Jan Testowy", Decimal("369.00"), Decimal("368.99"))]


def test_roznice_osoba_tylko_po_jednej_stronie():
    wynik = roznice({"Anna Przykładowa": Decimal("1.00")}, {"Jan Testowy": Decimal("2.00")})
    assert wynik == [
        Roznica("Anna Przykładowa", Decimal("1.00"), None),
        Roznica("Jan Testowy", None, Decimal("2.00")),
    ]


def test_roznice_rowne_kwoty_w_innym_zapisie_to_nie_roznica():
    # Decimal("369") == Decimal("369.00") - porownujemy wartosci, nie zapis
    assert roznice({"Jan Testowy": Decimal("369")}, {"Jan Testowy": Decimal("369.00")}) == []
