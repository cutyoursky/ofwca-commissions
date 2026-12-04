# OFWCA Commissions – instrukcje dla Claude Code

## O projekcie
Aplikacja dla agencji ubezpieczeniowej. Właścicielka co miesiąc dostaje raporty prowizyjne
od towarzystw ubezpieczeniowych (TU) i musi rozliczyć prowizje swoich OFWCA (sprzedawców).
Aplikacja: import raportu → przypisanie transakcji do OFWCA → wyliczenie prowizji wg stawek
z aneksów → noty prowizyjne + podsumowanie marży właścicielki.

Projekt jest jednocześnie **publicznym projektem do portfolio**.

## Historia i podział pracy
- Etap 1 i etap 2 do importu raportu (parser UNIQA, silnik stawek, model bazy, seed)
  Igor napisał samodzielnie; Claude Code robił review i wyjaśniał (commity do 2026-12-01).
- Od 2026-12-04 Claude Code implementuje kolejne kroki; Igor projektuje (plan, reguły
  biznesowe, kontrakt `docs/models.ts`), akceptuje plan i robi review każdego kroku.
- Od 2026-12-04 (później) Claude Code pracuje samodzielnie: sam planuje i wykonuje kroki
  etapu na gałęzi i sam merguje do `main` (bez pull requestów, decyzja Igora); Igor robi review.

## Tryb pracy (NAJWAŻNIEJSZE)
- Pracujesz samodzielnie na gałęzi `etap-N-<temat>` (nigdy bezpośrednio na `main`),
  także w `parsers/` i `services/`.
- Sam planujesz kroki: plan etapu w `docs/plan-etap-N.md` (kroki, pliki, decyzje),
  odhaczasz kroki w trakcie. Źródło zadań: GitHub Issues + ten plan.
- Każdy krok: TDD (najpierw czerwony test, potem kod; test zielony od razu → sprawdź,
  że potrafi zawieść) → `pytest -v` zielony → commit na gałęzi. Jeden krok = jeden commit,
  `git add` konkretnych plików, nigdy `git add .`. Nie przerywasz po kroku, idziesz dalej.
- Testy pojedynczych pól, nie tylko liczby elementów.
- Koniec etapu (albo większej części): wszystkie testy zielone → `git switch main`,
  `git merge --ff-only <gałąź>`, `git push`. Bez pull requestów.
  W końcowej wiadomości do Igora: lista kroków (zmienione pliki, nowe testy), wynik testów,
  sekcja „Co warto zrozumieć” (najważniejsze decyzje i miejsca w kodzie) i co Igor musi
  zrobić u siebie (np. `alembic upgrade head`, kroki na prawdziwych danych).
- ZATRZYMAJ SIĘ i zapytaj tylko gdy:
  - potrzebna jest decyzja biznesowa, której nie rozstrzygają „Reguły biznesowe”,
  - trzeba zmienić `docs/models.ts`,
  - potrzebny jest prawdziwy plik albo format raportu TU,
  - trzeba dodać zależność lub technologię spoza bieżącego etapu.
  Pytanie zbierz razem z kontekstem i propozycją rozwiązania; jeśli się da,
  rób w międzyczasie inne, niezależne kroki.
- Nie zmieniaj `docs/models.ts` bez wyraźnej prośby – to kontrakt danych.
- Terminal: Windows cmd; testy z korzenia repo (`pytest -v`), skrypty, `alembic` i API z folderu
  `backend` (`python -m scripts.<nazwa>`, `alembic upgrade head`,
  `uvicorn app.api.main:create_app --factory --reload` -> http://127.0.0.1:8000/docs).
  Demo bez `.env` (syntetyczne fixture): `python -m scripts.demo`.
  Aliasy nowego TU do istniejącej bazy: `python -m scripts.uzupelnij_osoby` (z `osoby.csv`).
- Frontend z folderu `frontend`: `npm start` (http://localhost:4200, proxy `/api` -> :8000),
  testy `npx ng test --watch=false` – uruchamiać ze ścieżki `C:\...` (cmd/PowerShell);
  z `c:\...` (Git Bash) Vitest zgłasza „failed to find the runner”.

## Etapy (każdy dodaje JEDNĄ technologię; nie wybiegaj naprzód)
1. ✅ **Python + pandas + pytest** – parser UNIQA Panel Agenta i silnik stawek
2. ✅ (kod) **SQLite + SQLAlchemy** – słowniki, stawki, import raportów, rozliczenie z bazy
3. ✅ (kod) **FastAPI** – endpointy wg `docs/models.ts` (v0.6)
4. ✅ (kod) **Angular + Angular Material** – ekrany: Import, Transakcje, Do wyjaśnienia,
   Stawki (z edycją), Rozliczenie (z zatwierdzaniem), Nota
5. Kolejne parsery: ✅ (kod) PZU → Hestia → WARTA → UNIQA USS

Aktualny etap: **5** – parser PZU gotowy (plan: `docs/plan-etap-5.md`), dalej Hestia.
Otwarte zadania: GitHub Issues.

## Twarde zasady – DANE WRAŻLIWE
- NIGDY nie otwieraj plików z folderu danych poza repo (ścieżka z `.env`: prawdziwe raporty,
  `osoby.csv`, `stawki.csv`, `app.db`). Kroki na prawdziwych danych uruchamia Igor.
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
- Problem ze stawką (brak daty / brak stawki / kilka stawek) blokuje podsumowanie miesiąca (422),
  ale nie listy transakcji: `ocen_import` zwraca problem przy transakcji -> ekran „Do wyjaśnienia”
- Stawki jednej osoby i produktu nie mogą się nakładać (wspólny typ polisy, AC i choć jeden dzień)
  – zapis przez API odrzucany (422); nowy aneks = zamknij starą stawkę datą „do”, dodaj nową
- Zatwierdzone rozliczenie jest zamrożone – zmiana stawek go nie przelicza: przy zatwierdzeniu
  prowizja każdej transakcji OFWCA trafia do `zatwierdzona_prowizja`, a zatwierdzony okres liczy się
  z niej (`rozliczenie._zamrozone`). Status dotyczy całego miesiąca. Zatwierdzić można tylko miesiąc
  bez „Do wyjaśnienia” (422); zatwierdzenie można cofnąć. W zatwierdzonym okresie nie wolno dodać
  ani usunąć importu, a stawki użytej w rozliczeniu – usunąć (`OkresZatwierdzony` -> 409)

## Zasady techniczne
- Kwoty w Pythonie: `Decimal` + `quantize(Decimal('0.01'), ROUND_HALF_UP)`; nigdy float ani `round()`
- W bazie kwoty jako `int` z sufiksem `_grosze`, procenty z sufiksem `_setne` (9% = 900);
  zamiana złotych na grosze tylko przez `app/services/kwoty.py: na_grosze`
- Numer polisy zawsze jako tekst; nazwy w kodzie tylko ASCII
- Parser = moduł z funkcją `parse(path) -> ParsedReport` (dataclassy z `app/parsers/models.py`),
  zarejestrowany w `app/parsers/__init__.py: PARSERY` pod `parser_key` TU (importer i API wybierają po nim);
  nowe TU w seedzie: `seed.PARSER_KEYS`
- Tabele (SQLAlchemy 2.0) w `app/tables.py`; relacja `relationship()` przy każdym kluczu obcym
- Funkcje w `services/` nie robią `commit` – robi go wywołujący (skrypt, później API)
- Kontrole importu przed dodaniem czegokolwiek do sesji (autoflush)
- Schemat bazy tylko przez Alembic: zmiana `tables.py` = nowa migracja
  (`alembic revision --autogenerate -m "..."`, przejrzeć plik); `test_migracje.py` pilnuje zgodności.
  Skrypty nie robią `create_all` (wyjątek: fixture testów)
- API (`app/api/`): routery tylko tłumaczą HTTP <-> serwisy; logika zostaje w `services/`.
  Schematy w `app/api/schemas.py` = typy z `docs/models.ts` (zmiana jednego = zmiana drugiego).
  Kwoty w JSON jako liczby (Decimal -> float dopiero przy wysyłce), okres jako 'YYYY-MM'.
  Błędy: 404 brak obiektu, 409 ten sam plik / zmiana w zatwierdzonym okresie,
  422 kontrole importu / brak stawki / zły okres / błędne dane,
  zawsze `{detail: "komunikat po polsku"}`
- Frontend: komponenty standalone, sygnały, OnPush; HTTP tylko przez `ApiService`
  (`src/app/api/api.ts`), błędy przez `komunikatBledu`. `src/app/api/models.ts` = kopia
  `docs/models.ts` (`test_kontrakt_frontend.py` pilnuje identyczności). Kwoty tylko
  wyświetlane (`KwotaPipe`) – frontend niczego nie przelicza.

## Struktura
```
backend/app/db.py, tables.py        baza: silnik, tabele
backend/alembic.ini, migrations/    migracje schematu (Alembic)
backend/app/api/                    FastAPI: main.py (create_app), deps, schemas, routery
backend/app/parsers/                parsery raportów TU + models.py
backend/app/services/               stawki, stawki_edycja, prowizja, rozliczenie, seed, kwoty,
                                    importer, porownanie, podsumowanie, zatwierdzanie
backend/scripts/                    skrypty uruchamiane lokalnie przez Igora; demo.py (fixture)
backend/tests/                      testy (pytest), conftest.py z fixture
backend/tests/fixtures/             syntetyczne pliki testowe
docs/models.ts                      kontrakt danych
frontend/src/app/api/               models.ts (kopia kontraktu), ApiService
frontend/src/app/ekrany/            ekrany: import, transakcje, do-wyjasnienia, rozliczenie, nota, stawki
frontend/src/app/wspolne/           formatowanie kwot / procentów / okresów
docs/plan-etap-N.md                 plan bieżącego etapu (kroki, decyzje, pytania)
```
