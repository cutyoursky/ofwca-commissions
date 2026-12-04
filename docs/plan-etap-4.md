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
- [ ] 11. Pull request do `main`

## Poza zakresem (wymaga decyzji Igora)
- Ekran **Do wyjaśnienia** – potrzebuje pól `problemy`, `stawkaId`, `prowizjaOfwca`
  przy transakcji (w kontrakcie: PÓŹNIEJ) = zmiana `docs/models.ts` + backend.
- Nota z listą transakcji OFWCA – ta sama potrzeba (prowizja per transakcja).
- Edycja stawek, zatwierdzanie rozliczeń.

## Pytania do Igora
1. Czy dopisać do `docs/models.ts` endpoint `DELETE /api/importy/{id} -> 204 | 404 BladApi`?
2. Ekran „Do wyjaśnienia” i nota z transakcjami: czy rozszerzamy kontrakt o
   `prowizjaOfwca` + `problemy` per transakcja (nowy endpoint, np.
   `GET /api/importy/{id}/prowizje`) w tym etapie, czy w osobnym?
