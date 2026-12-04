from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Roznica:
    """Osoba, dla ktorej dwa rozliczenia daja inna kwote (None = brak osoby po tej stronie)."""

    osoba: str
    lewa: Decimal | None
    prawa: Decimal | None


def sumy_per_osoba(
    sumy_per_alias: dict[str, Decimal], osoba_aliasu: dict[str, str]
) -> dict[str, Decimal]:
    """Sumy per alias -> sumy per osoba; alias bez osoby zostaje pod wlasna nazwa."""
    wynik: dict[str, Decimal] = {}
    for alias, suma in sumy_per_alias.items():
        osoba = osoba_aliasu.get(alias, alias)
        wynik[osoba] = wynik.get(osoba, Decimal(0)) + suma
    return wynik


def roznice(lewe: dict[str, Decimal], prawe: dict[str, Decimal]) -> list[Roznica]:
    """Osoby z rozna kwota albo obecne tylko po jednej stronie, posortowane po osobie."""
    wynik = []
    for osoba in sorted(lewe.keys() | prawe.keys()):
        lewa = lewe.get(osoba)
        prawa = prawe.get(osoba)
        if lewa != prawa:
            wynik.append(Roznica(osoba, lewa, prawa))
    return wynik
