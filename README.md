# OFWCA Commissions

Aplikacja do rozliczania prowizji w agencji ubezpieczeniowej.

Agencja co miesiąc dostaje od towarzystw ubezpieczeniowych (TU) raporty prowizyjne.
Część polis sprzedali jej współpracownicy (OFWCA), którym należy się prowizja wg stawek
z aneksów do umów. Aplikacja:

1. **importuje raport TU** (Excel) – każdy wiersz to transakcja przypisana do sprzedawcy,
2. **dobiera stawkę** dla każdej transakcji (OFWCA × produkt × typ polisy × AC, wg daty sprzedaży),
3. **liczy prowizję** OFWCA i **marżę agencji** za miesiąc; transakcje, dla których nie da się
   jednoznacznie dobrać stawki, trafiają na ekran **Do wyjaśnienia** (program nie zgaduje),
4. **wystawia noty prowizyjne** do druku / PDF i pozwala **zatwierdzić miesiąc** – kwoty zostają
   zamrożone, późniejsza zmiana stawek ich nie zmienia,
5. pozwala **prowadzić stawki z aneksów** (dodawanie, zmiana, zamykanie datą) – z kontrolą,
   że stawki tej samej osoby i produktu się nie nakładają.

## Technologie

| Warstwa | Technologia |
|---|---|
| Parsery raportów, logika | Python 3, pandas, `Decimal` (kwoty co do grosza) |
| Baza | SQLite, SQLAlchemy 2.0, Alembic |
| API | FastAPI (kontrakt danych: [`docs/models.ts`](docs/models.ts)) |
| Frontend | Angular 22, Angular Material |
| Testy | pytest, Vitest |

## Uruchomienie demo (syntetyczne dane)

Repozytorium nie zawiera prawdziwych danych. Demo korzysta z syntetycznych plików
z `backend/tests/fixtures/` (fikcyjne osoby, stawki, raport UNIQA za 08/2026 i raport PZU za 09/2026).

Backend (Windows, z folderu `backend`):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m scripts.demo
```

API działa na http://127.0.0.1:8000 (dokumentacja: http://127.0.0.1:8000/docs).

Frontend (drugi terminal):

```
cd frontend
npm install
npm start
```

Aplikacja: http://localhost:4200 (dev-server przekazuje `/api` do backendu – `frontend/proxy.conf.json`).

## Praca na prawdziwych danych

Ścieżki do danych i bazy są w pliku `.env` (poza repozytorium):

```
DATA_DIR=...           # folder z osoby.csv, stawki.csv i raportami
DATABASE_URL=sqlite:///...app.db
```

Z folderu `backend`: `alembic upgrade head` (także po każdej aktualizacji kodu), `python -m scripts.seed_baza`, potem
`uvicorn app.api.main:create_app --factory --reload`.

Nowe TU w istniejącej bazie (np. PZU): dopisz do `osoby.csv` wiersze `PZU;login;Imię Nazwisko;rodzaj`
(login z kolumny „Użytkownik prowizyjny” raportu) i uruchom `python -m scripts.uzupelnij_osoby`
– doda tylko brakujące towarzystwa, osoby i aliasy. Stawki nowego TU wpisuje się na ekranie Stawki.

## Obsługiwane raporty

| TU | Raport | Podstawa | Sprzedawca |
|---|---|---|---|
| UNIQA | Panel Agenta, arkusz „Plik prowizyjny” | suma inkaso (HP…, AC, RID) | kolumna „OFWCA” |
| PZU | „Bieżąca prowizja należna” (Everest) | „Kwota inkaso”, produkt = „Umowa” | „Użytkownik prowizyjny” |

Parser wybierany jest po `parser_key` towarzystwa (`backend/app/parsers/__init__.py`).

## Testy

```
pip install -r backend/requirements-dev.txt
pytest -v                          # z korzenia repo: backend
cd frontend && npx ng test         # frontend
```

## Reguły biznesowe (skrót)

- Stawka wybierana wg **daty sprzedaży**; brak stawki albo dwie pasujące → błąd (program nie zgaduje).
- Prowizja = podstawa × stawka, zaokrąglona do grosza **dla każdej transakcji**; korekty (ujemna podstawa) zmniejszają prowizję.
- Import przechodzi w całości albo wcale: ten sam plik drugi raz, nieznany sprzedawca
  albo suma niezgodna z okładką raportu → import odrzucony.
- PESEL i nazwiska klientów nie są zapisywane.

## Status

Etapy 1–4 gotowe (parser UNIQA, baza, API, frontend). Etap 5: parser PZU gotowy; dalej Hestia, WARTA, UNIQA USS.
