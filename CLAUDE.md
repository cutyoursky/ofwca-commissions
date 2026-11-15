# OFWCA Commissions – instrukcje dla Claude Code

## O projekcie
Aplikacja dla agencji ubezpieczeniowej. Właścicielka co miesiąc dostaje raporty prowizyjne
od towarzystw ubezpieczeniowych (TU) i musi rozliczyć prowizje swoich OFWCA (sprzedawców).
Aplikacja: import raportu → przypisanie transakcji do OFWCA → wyliczenie prowizji wg stawek
z aneksów → noty prowizyjne + podsumowanie marży właścicielki.

Projekt jest jednocześnie **publicznym projektem do portfolio** i **projektem do nauki**.

## Sposób pracy (NAJWAŻNIEJSZE)
Właściciel repo uczy się programowania. Celem jest jego zrozumienie, nie szybkość.

- **Logikę w `parsers/` i `services/` pisze właściciel, nie Ty.** Twoja rola tam:
  review, wskazywanie błędów, pytania naprowadzające, wyjaśnienia. Nie podawaj
  gotowej implementacji, chyba że wprost o nią poprosi.
- Możesz pisać samodzielnie: konfigurację, `.gitignore`, pre-commit, szkielet projektu,
  generatory syntetycznych plików testowych, boilerplate.
- Przed pisaniem czegokolwiek: krótki plan (pliki, funkcje, decyzje) i czekaj na akceptację
- Małe kroki: jedno zadanie = jeden mały, działający commit
- Wyjaśniaj krótko i konkretnie; nowe pojęcie = jedno zdanie definicji + przykład z tego repo
- Nie dodawaj zależności ani technologii spoza bieżącego etapu bez pytania
- Nie zmieniaj `docs/models.ts` bez wyraźnej prośby – to kontrakt danych

## Etapy (każdy dodaje JEDNĄ technologię; nie wybiegaj naprzód)
1. **Python + pandas + pytest** – parser UNIQA Panel Agenta i silnik stawek, bez bazy i API.
   Kryterium ukończenia: wynik zgodny z ręczną notą prowizyjną za dany miesiąc.
2. **SQLite + SQLAlchemy** – zapis słowników, stawek, importów
3. **FastAPI** – endpointy wg `docs/models.ts`
4. **Angular + Angular Material** – ekrany: Import, Do wyjaśnienia, Stawki, Rozliczenie, Noty
5. Kolejne parsery: PZU → Hestia → WARTA → UNIQA USS

Aktualny etap: **1**

## Twarde zasady – DANE WRAŻLIWE
- NIGDY nie umieszczaj w kodzie, testach, seedach ani commitach: prawdziwych nazwisk,
  numerów polis, stawek prowizyjnych, PESEL, kwot z prawdziwych raportów
- Prawdziwe dane żyją wyłącznie poza repo (ścieżka z `.env`) lub w `data/` (gitignore)
- Testy w repo używają WYŁĄCZNIE syntetycznych plików w `tests/fixtures/`
  (ten sam układ kolumn co raport TU, fikcyjne wartości)
- Test zgodności z prawdziwą notą uruchamiany jest lokalnie na plikach spoza repo
  i pomijany (`skip`), gdy ich brak
- PESEL z raportów jest odrzucany przy imporcie; nie zapisujemy nazwisk ubezpieczających
- Jeśli zadanie wymaga prawdziwego pliku – zatrzymaj się i zapytaj

## Reguły biznesowe
- Stawka = OFWCA × produkt (× opcjonalnie typ polisy: nowa / wznowienie); brak kategorii
- Stawka wybierana wg **daty sprzedaży** (dataOd <= dataSprzedazy <= dataDo)
- Korekta (zwrot, anulacja) dostaje stawkę pierwotnej polisy; ujemna podstawa zmniejsza prowizję
- Okres rozliczenia transakcji = **miesiąc, za który jest raport TU**
- Prowizja OFWCA = podstawa × procent, zaokrąglona do grosza **dla każdej transakcji**
- **Podstawa naliczenia** zależy od TU – każdy parser wskazuje właściwą kolumnę
- Właścicielka = OFWCA z `czyWlascicielka = true`: bez stawek i noty
- Nowy kod produktu z raportu → nowy Produkt bez stawek → problem `brak_stawki`
- Zatwierdzone rozliczenie jest zamrożone – zmiana stawek go nie przelicza

## Zasady techniczne
- Kwoty: `Decimal` + `quantize(Decimal('0.01'), ROUND_HALF_UP)`; nigdy float ani `round()`
- W SQLite kwoty jako liczby całkowite (grosze)
- Numer polisy zawsze jako tekst
- Każdy parser = klasa po `BaseParser`: `detect(path) -> bool`, `parse(path) -> DataFrame`
- Wspólny format wyjściowy parsera: nr_polisy, kod_produktu, data_sprzedazy (może być None),
  typ_polisy (może być None), czy_korekta, podstawa, prowizja_tu, alias_ofwca

## Struktura
```
backend/app/{parsers,services}/     etap 1
backend/app/{models,api}/           etapy 2–3
backend/tests/fixtures/             syntetyczne raporty
backend/seed/demo/                  fikcyjne dane demo
docs/models.ts                      kontrakt danych
frontend/                           etap 4
data/                               gitignore
```
