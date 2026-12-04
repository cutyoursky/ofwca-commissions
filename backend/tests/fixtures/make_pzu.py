"""Generuje SYNTETYCZNY raport PZU "Biezaca prowizja nalezna" (pzu_sample.xlsx).

Uklad jak w prawdziwym raporcie (tytul, parametry, naglowki, transakcje, wiersz
"Podsumowanie:"), ale wszystkie wartosci sa zmyslone. Kwoty zapisane tekstem w formacie
polskim ("1 200,00"), tak jak pokazuje je raport.

Uruchomienie (z folderu backend): python tests/fixtures/make_pzu.py
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from openpyxl import Workbook

HEADERS = [
    "Data",
    "Data księgowa",
    "Okres rozliczeniowy",
    "Numer transakcji",
    "Produkt",
    "Polisa",
    "Umowa",
    "Konto klienta",
    "Przypis składki",
    "Kwota inkaso",
    "Stawka prowizji",
    "Kwota prowizji",
    "Typ polisy",
    "Typ stawki",
    "Typ transakcji",
    "Rodzaj transakcji",
    "Kod pośrednika",
    "Typ prowizji dla OFWCA",
    "Stawka prowizji dla OFWCA",
    "Kwota prowizji dla OFWCA",
    "Użytkownik zawierający polisę",
    "Plan prowizyjny OFWCA",
    "Użytkownik realizujący transakcję",
    "Użytkownik przyjmujący inkaso",
    "Użytkownik otrzymujący prowizję",
    "Pesel otrzymującego prowizję",
    "Polisa z opiekunem w mojePZU",
    "Użytkownik prowizyjny",
    "Przyczyna zmniejszenia prowizji - nieterminowa płatność klienta",
    "UG",
]

OKRES = "2026-09"


def kwota_pl(wartosc: Decimal) -> str:
    """Decimal -> tekst jak w raporcie: '1 200,00', '-400,00'."""
    tekst = f"{wartosc:,.2f}"  # '1,200.00'
    return tekst.replace(",", " ").replace(".", ",")


def prowizja(inkaso: str, procent: str) -> Decimal:
    return (Decimal(inkaso) * Decimal(procent) / 100).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


# (data, polisa, produkt, umowa, inkaso, procent, typ polisy, typ transakcji, alias)
TRANSAKCJE = [
    (date(2026, 9, 3), "PZU-TEST-0001", "PZU Auto", "PZU Auto OC", "1200.00", "9.0",
     "Nowy biznes", "Wystawienie polisy", "JTESTOWY"),
    (date(2026, 9, 10), "PZU-TEST-0002", "PZU Auto", "PZU Auto AC", "2500.50", "12.0",
     "Wznowienie pasywne", "Wznowienie", "JTESTOWY"),
    (date(2026, 9, 15), "PZU-TEST-0003", "PZU Auto", "PZU Auto NNW", "150.00", "22.0",
     "Wznowienie aktywne", "Wznowienie", "APRZYKLADOWA"),
    (date(2026, 9, 20), "PZU-TEST-0004", "PZU Auto", "PZU Auto OC", "-400.00", "9.0",
     "Nowy biznes", "Anulowanie", "APRZYKLADOWA"),
    (date(2026, 9, 25), "PZU-TEST-0005", "OC Zawodowe", "OC zawodowe pozostałe", "6000.00", "1.5",
     "Nowy biznes", "Wystawienie polisy", "WDEMO"),
    (date(2026, 9, 28), "PZU-TEST-0006", "PZU Auto", "PZU Pomoc w Drodze", "80.00", "12.0",
     "Wznowienie pasywne", "Wznowienie", "JTESTOWY"),
]

wb = Workbook()
ws = wb.active
assert ws is not None
ws.title = "Raport"

ws.append(["Bieżąca prowizja należna"])
ws.append(["Parametry raportu:", f"Okres rozliczeniowy: {OKRES}; USO: TEST; Zestawienie prowizyjne: null"])
ws.append(["Aktualność danych Everest:", "2026-10-02 06:00"])
ws.append([])
ws.append(HEADERS)

suma_inkaso = Decimal(0)
suma_prowizji = Decimal(0)
for nr, (data, polisa, produkt, umowa, inkaso, procent, typ, transakcja, alias) in enumerate(
    TRANSAKCJE, start=1
):
    kwota = prowizja(inkaso, procent)
    suma_inkaso += Decimal(inkaso)
    suma_prowizji += kwota
    wiersz = {
        "Data": data,
        "Data księgowa": data,
        "Okres rozliczeniowy": OKRES,
        "Numer transakcji": f"TR-TEST-{nr:04d}",
        "Produkt": produkt,
        "Polisa": polisa,
        "Umowa": umowa,
        "Przypis składki": kwota_pl(Decimal(inkaso)),
        "Kwota inkaso": kwota_pl(Decimal(inkaso)),
        "Stawka prowizji": procent.replace(".", ",") + "%",
        "Kwota prowizji": kwota_pl(kwota),
        "Typ polisy": typ,
        "Typ stawki": "Stawka bazowa",
        "Typ transakcji": transakcja,
        "Rodzaj transakcji": "Rata 1",
        "Kod pośrednika": "TEST-0000",
        "Użytkownik prowizyjny": alias,
        "Pesel otrzymującego prowizję": "PESEL-NIE-CZYTAC",  # znacznik: parser nie moze go czytac
        "UG": "Nie",
    }
    ws.append([wiersz.get(h) for h in HEADERS])

podsumowanie = {
    "Data": "Podsumowanie:",
    "Przypis składki": kwota_pl(suma_inkaso),
    "Kwota inkaso": kwota_pl(suma_inkaso),
    "Kwota prowizji": kwota_pl(suma_prowizji),
}
ws.append([podsumowanie.get(h) for h in HEADERS])

wb.save(Path(__file__).parent / "pzu_sample.xlsx")
print(f"suma inkaso {suma_inkaso}, suma prowizji {suma_prowizji}")
