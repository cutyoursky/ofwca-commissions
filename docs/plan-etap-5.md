# Plan etapu 5 – kolejne parsery (część 1: PZU)

Gałąź: `etap-5-pzu`. Kontrakt `docs/models.ts` bez zmian (`ParserKey` ma już `'pzu'`,
a `kodProduktu` przewiduje np. `'PZU Auto OC'`).

## Format raportu PZU „Bieżąca prowizja należna” (ze zrzutu od Igora, dane wyczyszczone)
- Nad tabelą: tytuł, „Parametry raportu:” | „Okres rozliczeniowy: RRRR-MM; USO: …; …”,
  „Aktualność danych Everest: …”.
- Wiersz nagłówków (m.in. Data, Okres rozliczeniowy, Numer transakcji, Produkt, Polisa, Umowa,
  Kwota inkaso, Kwota prowizji, Typ polisy, Typ transakcji, Użytkownik prowizyjny,
  Pesel otrzymującego prowizję), potem transakcje, na końcu wiersz „Podsumowanie:” z sumami.
- Liczby w formacie polskim („6 113,00”), anulowania z kwotami ujemnymi.

## Decyzje
- Igor: alias OFWCA = **„Użytkownik prowizyjny”**; data sprzedaży = **„Data”**.
- Produkt (`kod_produktu`) = **„Umowa”** (PZU Auto OC / AC / NNW, Pomoc w Drodze, OC zawodowe…),
  nie „Produkt” (PZU Auto) – stawki w PZU są per umowa.
- Podstawa = **„Kwota inkaso”** (kontrakt), prowizja TU = „Kwota prowizji”, korekta = podstawa < 0.
- Okres z parametrów raportu („Okres rozliczeniowy: RRRR-MM”); suma kontrolna = „Kwota prowizji”
  z wiersza „Podsumowanie:”.
- Typ polisy: „Nowy biznes” → `nowa`, „Wznowienie …” (aktywne i pasywne) → `wznowienie`,
  puste → `null`, inna wartość → błąd (program nie zgaduje). Igor nie wie, czy aneksy rozróżniają
  wznowienie aktywne i pasywne – jeśli tak, trzeba będzie rozszerzyć kontrakt (`TypPolisy`).
- AC (moja decyzja, Igor: „zrób jak uważasz”): `czy_ac = True` dla umowy z „AC” w nazwie
  (PZU Auto AC). Umowa AC i tak jest osobnym produktem, więc stawka może mieć AC „dowolne”;
  flaga zostaje spójna z UNIQA (pokazuje AC na ekranie Transakcje).
- Kolumna PESEL nigdy nie jest czytana do modelu (jak w UNIQA).
- Parser szuka wiersza nagłówków po „Numer transakcji”, więc liczba wierszy nad tabelą może się
  zmieniać. Brak wymaganych kolumn → `ValueError` („to nie jest raport PZU?”) → 422.
- Wybór parsera po `Towarzystwo.parser_key` (rejestr `app/parsers/PARSERY`).

## Kroki
- [x] 1. Ten plan
- [x] 2. Syntetyczny raport PZU: `tests/fixtures/make_pzu.py` → `pzu_sample.xlsx`
- [x] 3. Parser `app/parsers/pzu.py`: okres, suma kontrolna, transakcje (wszystkie pola), liczby
  w formacie polskim, błędy
- [x] 4. Rejestr parserów; importer i API wybierają parser po `parser_key`; import PZU przez API
- [x] 5. Seed: TU PZU (`PARSER_KEYS`), osoby i stawki PZU w fixture, demo importuje też PZU;
  `seed_osoby` dopisuje tylko brakujące + skrypt `uzupelnij_osoby` (aliasy PZU do istniejącej bazy);
  `importuj_raport <plik> [TU]`
- [x] 6. Docs (CLAUDE.md, README), merge do `main`

## Do sprawdzenia przez Igora na prawdziwym pliku
- ~~Czy plik to `.xlsx`?~~ Tak – Igor potwierdził (2026-12-11), parser czyta pierwszy arkusz przez pandas.
- Import prawdziwego raportu PZU: aliasy z „Użytkownik prowizyjny” muszą być w `osoby.csv`
  (wiersze `PZU;login;Imię Nazwisko;rodzaj`) → `python -m scripts.uzupelnij_osoby`;
  stawki PZU – przez ekran Stawki.
