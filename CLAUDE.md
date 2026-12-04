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
- Terminal: Windows cmd; testy z korzenia repo (`pytest -v`), skrypty, `alembic` i API z folderu
  `backend` (`python -m scripts.<nazwa>`, `alembic upgrade head`,
  `uvicorn app.api.main:create_app --factory --reload` -> http://127.0.0.1:8000/docs).

## Etapy (każdy dodaje JEDNĄ technologię; nie wybiegaj naprzód)
1. ✅ **Python + pandas + pytest** – parser UNIQA Panel Agenta i silnik stawek
2. ✅ (kod) **SQLite + SQLAlchemy** – słowniki, stawki, import raportów, rozliczenie z bazy
3. ✅ (kod) **FastAPI** – endpointy wg `docs/models.ts` (v0.3)
4. **Angular + Angular Material** – ekrany: Import, Do wyjaśnienia, Stawki, Rozliczenie, Noty
5. Kolejne parsery: PZU → Hestia → WARTA → UNIQA USS

Aktualny etap: **3** – kod gotowy (słowniki, importy z uploadem, podsumowanie miesiąca).
Otwarte przed etapem 4: Igor uruchamia krok 7 etapu 2 na prawdziwym raporcie
(`porownaj_baza_csv` musi dać „WYNIK: zgodne”) i sprawdza API na swojej bazie.
Pola oznaczone w `docs/models.ts` jako PÓŹNIEJ (statusy, problemy transakcji, zatwierdzanie
rozliczeń) wymagają decyzji, w którym etapie je robimy.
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
- API (`app/api/`): routery tylko tłumaczą HTTP <-> serwisy; logika zostaje w `services/`.
  Schematy w `app/api/schemas.py` = typy z `docs/models.ts` (zmiana jednego = zmiana drugiego).
  Kwoty w JSON jako liczby (Decimal -> float dopiero przy wysyłce), okres jako 'YYYY-MM'.
  Błędy: 404 brak obiektu, 409 ten sam plik, 422 kontrole importu / brak stawki / zły okres,
  zawsze `{detail: "komunikat po polsku"}`

## Struktura
```
backend/app/db.py, tables.py        baza: silnik, tabele
backend/alembic.ini, migrations/    migracje schematu (Alembic)
backend/app/api/                    FastAPI: main.py (create_app), deps, schemas, routery
backend/app/parsers/                parsery raportów TU + models.py
backend/app/services/               stawki, prowizja, rozliczenie, seed, kwoty, importer,
                                    porownanie, podsumowanie
backend/scripts/                    skrypty uruchamiane lokalnie przez Igora
backend/tests/                      testy (pytest), conftest.py z fixture
backend/tests/fixtures/             syntetyczne pliki testowe
docs/models.ts                      kontrakt danych
frontend/                           etap 4
```
