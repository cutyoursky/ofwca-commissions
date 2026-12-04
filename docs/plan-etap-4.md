# Plan etapu 4 – Angular + Angular Material

Gałąź: `etap-4-angular`. Kontrakt: `docs/models.ts` v0.3 (bez zmian w tym etapie,
chyba że Igor zdecyduje inaczej – patrz „Pytania”).

## Decyzje
- Angular 22 (standalone components, signals), Angular Material, SCSS, bez SSR.
- Połączenie z API przez **proxy dev-servera** (`proxy.conf.json`: `/api` -> `http://127.0.0.1:8000`),
  nie przez CORS – backend zostaje bez zmian, frontend woła względne `/api/...`.
- Typy TS = kopia `docs/models.ts` w `frontend/src/app/api/models.ts`
  (docs/models.ts pozostaje źródłem prawdy; test pilnuje, że pliki są identyczne).
- Jeden serwis `ApiService` (HttpClient) – metoda na każdy endpoint; ekrany nie wołają HttpClient.
- Błędy API: komunikat z `detail` pokazywany w snackbarze / na ekranie.
- Testy: domyślny runner Angular CLI; serwis testowany przez `HttpTestingController`,
  komponenty – render z podstawionym serwisem.

## Kroki
- [x] 1. Backend: `DELETE /api/importy/{id}` (204/404) – potrzebne ekranowi Import
- [x] 2. Ten plan
- [x] 3. Szkielet: `ng new frontend`, Angular Material, proxy, layout (toolbar + menu ekranów), routing
- [x] 4. Model + `ApiService` (wszystkie endpointy z kontraktu) + testy
- [x] 5. Ekran **Import**: wybór TU, upload pliku, lista importów, usuwanie, błędy 409/422
- [x] 6. Ekran **Transakcje importu** (z listy importów): tabela transakcji
- [x] 7. Ekran **Stawki**: tabela stawek z filtrem OFWCA / produkt (tylko odczyt – API nie ma edycji)
- [x] 8. Ekran **Rozliczenie**: wybór okresu, kafelki prowizja TU / wypłaty / marża, tabela not
- [x] 9. Ekran **Noty**: nota dla jednej OFWCA z rozliczenia, widok do druku
- [x] 10. README: jak uruchomić backend + frontend; `scripts.demo` (baza z fixture); aktualizacja CLAUDE.md
- [x] Poprawka znaleziona w teście na żywo: komunikat 409 podawał nazwę pliku tymczasowego
- [x] 11. Pull request do `main` (#3, zmergowany)

## Część 2 – Do wyjaśnienia (gałąź `etap-4-do-wyjasnienia`, decyzja Igora: rozszerzamy kontrakt)
- [x] 12. Rodzaj problemu przy wyborze stawki (`BrakDaty`, `BrakStawki`, `KilkaStawek` – nadal `ValueError`),
  `Stawka.id` z bazy
- [x] 13. `ocen_import` (stawka, prowizja albo problem dla każdej transakcji) i `do_wyjasnienia`
- [x] 14. Kontrakt v0.4: `Transakcja.stawkaId/prowizjaOfwca/problemy`, `DELETE /api/importy/{id}`,
  `GET /api/do-wyjasnienia`; schematy i API
- [x] 15. Frontend: prowizja OFWCA i problem na ekranie Transakcje, `ApiService.doWyjasnienia`
- [x] 16. Ekran **Do wyjaśnienia** + menu + link z Rozliczenia przy 422
- [x] 17. Pull request do `main` (#4, zmergowany)

## Część 3 – edycja stawek (gałąź `etap-4-edycja-stawek`)
- [x] 18. Serwis `stawki_edycja`: dodaj / zmień / usuń z kontrolami; `kwoty.na_setne` (też w seedzie)
- [x] 19. Kontrakt v0.5: `StawkaZapis`, POST / PUT / DELETE `/api/stawki`; błędy walidacji jako `{detail: tekst}`
- [x] 20. Formularz stawki (okno), `ApiService` dodaj / zmień / usuń
- [x] 21. Ekran Stawki: dodawanie, zmiana, usuwanie
- [x] 22. Do wyjaśnienia: „Dodaj stawkę” z wypełnionym formularzem, link do stawek przy nakładaniu;
  filtr stawek z adresu
- [x] 23. Pull request do `main` (#5, zmergowany)

Decyzja (do potwierdzenia przez Igora): stawki **nie mogą się nakładać** (ta sama osoba i produkt,
wspólny typ polisy, AC i choć jeden dzień) – backend odrzuca zapis (422). Nowy aneks = najpierw
zamknij starą stawkę datą „do”. Wynika z reguły „dwie pasujące stawki → błąd”, ale łapie błąd
przy wpisywaniu, a nie dopiero przy rozliczeniu. Stawki z seedu CSV nie są tak sprawdzane.

## Część 4 – zatwierdzanie rozliczeń (gałąź `etap-4-zatwierdzanie`)
Decyzje Igora: zatwierdzenie można cofnąć; zatwierdzony miesiąc blokuje dodawanie i usuwanie
importów; nie można zatwierdzić miesiąca z transakcjami „Do wyjaśnienia”.
Moje decyzje (do potwierdzenia): status dotyczy całego miesiąca (nie pojedynczej noty); stawki
użytej w zatwierdzonym rozliczeniu nie można usunąć (można ją zmienić lub zamknąć datą „do”).
- [x] 24. Tabele `zatwierdzenie`, `zatwierdzona_prowizja` + migracja
- [x] 25. Serwis `zatwierdzanie`: zatwierdź (zapis prowizji każdej transakcji OFWCA), cofnij
- [x] 26. Zatwierdzony okres liczony z zapisanych prowizji (podsumowanie, transakcje, do wyjaśnienia)
- [x] 27. Blokady 409: import i usunięcie importu w zatwierdzonym okresie, usunięcie użytej stawki
- [x] 28. Kontrakt v0.6 + API: status, POST / DELETE `/api/podsumowanie/{okres}/zatwierdzenie`
- [x] 29. Frontend: status miesiąca, Zatwierdź / Cofnij, status na nocie
- [ ] 30. Pull request do `main`; u Igora: `alembic upgrade head` (nowa migracja)

## Poza zakresem (wymaga decyzji Igora)
- Nota z listą transakcji OFWCA – dane już są (`prowizjaOfwca` per transakcja), brak endpointu
  „transakcje OFWCA za okres”.

## Pytania do Igora
1. ~~DELETE w kontrakcie~~ – tak (v0.4).
2. ~~Do wyjaśnienia~~ – rozszerzamy kontrakt w etapie 4 (v0.4).
