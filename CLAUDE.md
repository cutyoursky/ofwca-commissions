# OFWCA Commissions – instrukcje dla Claude Code

## O projekcie
Aplikacja dla agencji ubezpieczeniowej. Właścicielka co miesiąc dostaje raporty prowizyjne
od towarzystw ubezpieczeniowych (TU) i musi rozliczyć prowizje swoich OFWCA (sprzedawców).
Aplikacja: import raportu → przypisanie transakcji do OFWCA → wyliczenie prowizji wg stawek
z aneksów → noty prowizyjne + podsumowanie marży właścicielki.

Projekt jest jednocześnie **publicznym projektem do portfolio**.

## Tryb pracy (od 2026-12-04, NAJWAŻNIEJSZE)
- Kod piszesz Ty (Claude Code), także w `parsers/` i `services/`. Igor robi review po każdym kroku.
- Jeden krok z planu na raz. Po kroku STOP i podsumowanie: zmienione pliki,
  nowe testy (nazwy), wynik `pytest -v`, wyjaśnienie kroku w 5 zdaniach.
- TDD: najpierw czerwony test, potem kod. Test zielony od razu → sprawdź,
  że potrafi zawieść (zepsuj, czerwony, przywróć, `pytest -v` jeszcze raz).
- Testy pojedynczych pól, nie tylko liczby elementów.
- Nie commituj bez polecenia "commituj". `git add` konkretnych plików,
  nigdy `git add .`. Jeden krok = jeden commit.
- Nie dodawaj zależności ani technologii spoza bieżącego etapu bez pytania.
- Nie zmieniaj `docs/models.ts` bez wyraźnej prośby – to kontrakt danych.
- Terminal: Windows cmd; testy z korzenia repo (`pytest -v`), skrypty i `alembic` z folderu
  `backend` (`python -m scripts.<nazwa>`, `alembic upgrade head`).

## Etapy (każdy dodaje JEDNĄ technologię; nie wybiegaj naprzód)
1. ✅ **Python + pandas + pytest** – parser UNIQA Panel Agenta i silnik stawek
2. **SQLite + SQLAlchemy** – słowniki, stawki, import raportów, rozliczenie z bazy
3. **FastAPI** – endpointy wg `docs/models.ts`
4. **Angular + Angular Material** – ekrany: Import, Do wyjaśnienia, Stawki, Rozliczenie, Noty
5. Kolejne parsery: PZU → Hestia → WARTA → UNIQA USS

Aktualny etap: **2** – kod gotowy; do zamknięcia: Igor uruchamia krok 7 na prawdziwym raporcie
(`porownaj_baza_csv` musi dać „WYNIK: zgodne”). Potem etap 3.
Kroki etapu 2: 1 fundament ✅, 2 słowniki ✅, 3 stawki w bazie ✅, 4 seed ✅, 5 import raportu ✅,
6 rozliczenie z bazy ✅, 7 porównanie baza = CSV (skrypt ✅, przebieg na prawdziwym raporcie – Igor),
8 Alembic ✅.

## Twarde zasady – DANE WRAŻLIWE
- NIGDY nie otwieraj plików z `Desktop\ofwca-data` (prawdziwe raporty, `osoby.csv`,
  `stawki.csv`, `app.db`). Kroki na prawdziwych danych uruchamia Igor.
- NIGDY nie umieszczaj w kodzie, testach, seedach ani commitach: prawdziwych nazwisk,
  numerów polis, stawek prowizyjnych, PESEL, kwot z prawdziwych raportów
- Prawdziwe dane żyją wyłącznie poza repo (ścieżki z `.env`)
- Testy w repo używają WYŁĄCZNIE syntetycznych plików w `backend/tests/fixtures/`
- PESEL z raportów jest odrzucany przy imporcie; nie zapisujemy nazwisk ubezpieczających
- Jeśli zadanie wymaga prawdziwego pliku – zatrzymaj się i zapytaj

## Reguły biznesowe
- Stawka = OFWCA × produkt (× opcjonalnie typ polisy, × opcjonalnie AC); puste pole w stawce = dowolne
- Stawka wybierana wg **daty sprzedaży** (data_od <= data_sprzedazy <= data_do);
  brak daty / brak stawki / dwie pasujące stawki → błąd (program nie zgaduje)
- Korekta: ujemna podstawa zmniejsza prowizję
- Okres rozliczenia transakcji = **miesiąc, za który jest raport TU**
- Prowizja OFWCA = podstawa × procent, zaokrąglona do grosza **dla każdej transakcji**
- **Podstawa naliczenia** zależy od TU – każdy parser wskazuje właściwą kolumnę
- `Ofwca.rodzaj`: ofwca / wlascicielka / pracownik; nota i rozliczenie tylko dla `rodzaj = ofwca`
- Nieaktywny sprzedawca nadal jest rozliczany (korekty)
- Import: wszystkie transakcje (także właścicielki i pracownika); ten sam plik drugi raz → błąd;
  nieznane aliasy → jeden błąd z listą wszystkich; suma prowizji ≠ „Do Wypłaty” → błąd;
  nowy kod produktu → produkt tworzony automatycznie
- Zatwierdzone rozliczenie jest zamrożone – zmiana stawek go nie przelicza

## Zasady techniczne
- Kwoty w Pythonie: `Decimal` + `quantize(Decimal('0.01'), ROUND_HALF_UP)`; nigdy float ani `round()`
- W bazie kwoty jako `int` z sufiksem `_grosze`, procenty z sufiksem `_setne` (9% = 900);
  zamiana złotych na grosze tylko przez `app/services/kwoty.py: na_grosze`
- Numer polisy zawsze jako tekst; nazwy w kodzie tylko ASCII
- Parser = moduł z funkcją `parse(path) -> ParsedReport` (dataclassy z `app/parsers/models.py`)
- Tabele (SQLAlchemy 2.0) w `app/tables.py`; relacja `relationship()` przy każdym kluczu obcym
- Funkcje w `services/` nie robią `commit` – robi go wywołujący (skrypt, później API)
- Kontrole importu przed dodaniem czegokolwiek do sesji (autoflush)
- Schemat bazy tylko przez Alembic: zmiana `tables.py` = nowa migracja
  (`alembic revision --autogenerate -m "..."`, przejrzeć plik); `test_migracje.py` pilnuje zgodności.
  Skrypty nie robią `create_all` (wyjątek: fixture testów)

## Struktura
```
backend/app/db.py, tables.py        baza: silnik, tabele
backend/alembic.ini, migrations/    migracje schematu (Alembic)
backend/app/parsers/                parsery raportów TU + models.py
backend/app/services/               stawki, prowizja, rozliczenie, seed, kwoty, importer, porownanie
backend/scripts/                    skrypty uruchamiane lokalnie przez Igora
backend/tests/                      testy (pytest), conftest.py z fixture
backend/tests/fixtures/             syntetyczne pliki testowe
docs/models.ts                      kontrakt danych
frontend/                           etap 4
```
