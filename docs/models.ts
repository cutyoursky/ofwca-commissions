// ============================================================
// models.ts – kontrakt danych: frontend <-> backend
// WERSJA v0.6 – zgodna z bazą (migracje Alembic), API i ekranami etapu 4.
// Weryfikowana po każdym nowym parserze.
// Do czasu powstania frontendu leży w docs/models.ts
// Nazwy pól w camelCase (backend mapuje je ze snake_case)
//
// Zmiany względem v0.5:
// - zatwierdzanie rozliczenia miesiąca: PodsumowanieMiesiaca.status / dataZatwierdzenia,
//   POST / DELETE /api/podsumowanie/{okres}/zatwierdzenie; 409 dla zmian w zatwierdzonym okresie
// - status dotyczy całego miesiąca (nie pojedynczej noty) – pola PÓŹNIEJ z Rozliczenie usunięte
//
// Zmiany względem v0.4:
// - StawkaZapis + POST / PUT / DELETE /api/stawki – edycja stawek
// - błędy walidacji danych wejściowych też jako { detail: string }
//
// Zmiany względem v0.3:
// - Transakcja: stawkaId, prowizjaOfwca, problemy – wynik przypisania stawki
// - endpointy: DELETE /api/importy/{id}, GET /api/do-wyjasnienia
//
// Zmiany względem v0.2:
// - Ofwca.czyWlascicielka -> Ofwca.rodzaj ('ofwca' | 'wlascicielka' | 'pracownik')
// - Stawka.procent: 9 = 9% (było 0.09); doszło Stawka.czyAc i Transakcja.czyAc
// - Transakcja.ofwcaId zawsze znane (nieznany alias blokuje cały import)
// - pola, których backend jeszcze nie ma, przeniesione do komentarzy „PÓŹNIEJ”
// ============================================================

// ---------- Typy pomocnicze ----------
export type Id = number;
export type IsoDate = string;   // 'YYYY-MM-DD'
export type Okres = string;     // 'YYYY-MM' – miesiąc rozliczeniowy
export type Kwota = number;     // PLN, 2 miejsca po przecinku; backend liczy na Decimal
                                // (ROUND_HALF_UP), zaokrągla do 0.01 KAŻDĄ transakcję,
                                // sumy = suma zaokrąglonych transakcji

// Każdy błąd API (4xx) ma postać { detail: string } z komunikatem po polsku
export interface BladApi {
  detail: string;
}

// ---------- Słowniki ----------
export type ParserKey =
  | 'mock'
  | 'uniqa_panel'
  | 'pzu'
  | 'hestia'
  | 'warta'
  | 'uniqa_uss';

export interface Towarzystwo {
  id: Id;
  nazwa: string;            // 'PZU', 'WARTA'...
  parserKey: ParserKey;     // który parser czyta raporty tego TU
}

// Słownik produktów – budowany automatycznie przy imporcie
// (nowy kod w raporcie -> nowy Produkt bez stawek)
export interface Produkt {
  id: Id;
  towarzystwoId: Id;
  kodProduktu: string;      // dokładnie jak w raporcie: 'PZU Auto OC', 'CP UNIQA'
  // PÓŹNIEJ: nazwa: string – czytelna nazwa, jak w aneksie
}

// ---------- Ludzie ----------
// ofwca        – ma stawki i notę prowizyjną
// wlascicielka – bez stawek i noty, cała prowizja TU zostaje u niej
// pracownik    – transakcje importowane, ale bez stawek i noty
export type RodzajOfwca = 'ofwca' | 'wlascicielka' | 'pracownik';

export interface Ofwca {
  id: Id;
  imieNazwisko: string;
  aktywny: boolean;          // nieaktywny nadal jest rozliczany (korekty)
  rodzaj: RodzajOfwca;
  aliasy: OfwcaAlias[];
}

// Jak dana osoba nazywa się w raporcie konkretnego TU
// (login w PZU, 'IMIĘ NAZWISKO' w UNIQA, 'Nazwisko Imię' w WARTA)
export interface OfwcaAlias {
  towarzystwoId: Id;
  alias: string;
}

// ---------- Stawki (z aneksów) ----------
export type TypPolisy = 'nowa' | 'wznowienie';

// Stawka pasuje do transakcji, gdy zgadza się OFWCA i produkt, a pola null
// pasują do wszystkiego; dataOd <= dataSprzedazy <= dataDo.
// Brak pasującej stawki albo dwie pasujące = błąd (program nie zgaduje).
export interface Stawka {
  id: Id;
  ofwcaId: Id;
  produktId: Id;            // produkt należy do TU, więc TU jest już znane
  typPolisy: TypPolisy | null; // null = ta sama stawka dla nowej i wznowienia
  czyAc: boolean | null;    // null = ta sama stawka z AC i bez AC
  procent: number;          // 9 = 9%, 12.5 = 12,5%
  dataOd: IsoDate;
  dataDo: IsoDate | null;   // null = obowiązuje nadal
  aneksRef: string;         // np. 'Aneks 3 z 2026-05-01'
}

// Dane stawki wysyłane przy dodawaniu / zmianie (Stawka bez id).
// Backend odrzuca (422): osobę spoza rodzaj = 'ofwca', procent <= 0 albo > 100
// lub z więcej niż 2 miejscami po przecinku, dataDo < dataOd, pusty aneksRef
// oraz stawkę, która NAKŁADA SIĘ na inną stawkę tej osoby i produktu
// (wspólny typ polisy, AC i choć jeden dzień) – bo wtedy program nie wybrałby stawki.
// Nowy aneks = najpierw zamknij starą stawkę (dataDo), potem dodaj nową.
export type StawkaZapis = Omit<Stawka, 'id'>;

// ---------- Import raportu ----------
// Import przechodzi w całości albo wcale. Odrzucany, gdy:
// - ten sam plik był już zaimportowany (409),
// - raport ma aliasy nieznane w tym TU (422, komunikat z listą wszystkich),
// - suma prowizji z wierszy != suma kontrolna z okładki raportu (422).
export interface ImportBatch {
  id: Id;
  towarzystwoId: Id;
  okres: Okres;              // miesiąc, ZA KTÓRY jest raport TU – wszystkie transakcje
                             // z raportu idą do tego okresu, niezależnie od dat polis
  plikHash: string;          // SHA-256 pliku; blokuje ponowny import tego samego pliku
  liczbaTransakcji: number;
  sumaPodstawy: Kwota;
  sumaProwizjiTu: Kwota;                // policzona z wierszy
  sumaKontrolnaRaportu: Kwota | null;   // odczytana z okładki raportu ('Do Wypłaty')
  // PÓŹNIEJ: nazwaPliku: string; dataImportu: IsoDate;
  // PÓŹNIEJ: status: 'wczytany' | 'do_wyjasnienia' | 'gotowy'
}

// ---------- Transakcja = jeden wiersz z raportu ----------
export interface Transakcja {
  id: Id;
  batchId: Id;
  nrPolisy: string;          // string! numery mają myślniki i zera wiodące
  produktId: Id;             // zawsze znany (nowy kod -> nowy Produkt)
  ofwcaId: Id;               // zawsze znany (nieznany alias blokuje import)
  dataSprzedazy: IsoDate | null; // data zawarcia polisy -> wybiera stawkę
                                 // null = raport TU nie podaje daty
  typPolisy: TypPolisy | null;   // null = raport TU nie rozróżnia
  czyAc: boolean;
  czyKorekta: boolean;       // zwrot / anulacja / zmiana; ujemna podstawa zmniejsza prowizję

  podstawa: Kwota;           // PODSTAWA NALICZENIA prowizji OFWCA; może być ujemna.
                             // Każdy parser decyduje, która kolumna raportu nią jest
                             // (UNIQA: inkaso, PZU: kwota inkaso, WARTA: do ustalenia)
  prowizjaTu: Kwota;         // ile TU zapłaciło agencji za ten wiersz

  // Wynik przypisania stawki – liczony na bieżąco ze stawek w bazie.
  // Tylko rodzaj = 'ofwca'; właścicielka i pracownik: null, null, [].
  stawkaId: Id | null;           // null = problem albo osoba spoza OFWCA
  prowizjaOfwca: Kwota | null;   // podstawa × stawka, zaokrąglona do grosza
  problemy: ProblemTransakcji[]; // pusta = OK; niepusta -> ekran 'Do wyjaśnienia'
}

// Dlaczego program nie wyliczył prowizji (program nie zgaduje):
// brak_daty    – raport TU nie podał daty sprzedaży, a stawka zależy od daty
// brak_stawki  – żadna stawka nie pasuje (OFWCA × produkt × typ × AC × data)
// kilka_stawek – pasuje więcej niż jedna stawka (nakładające się aneksy)
export type ProblemTransakcji = 'brak_stawki' | 'brak_daty' | 'kilka_stawek';

// ---------- Rozliczenie miesiąca ----------
// Jedna pozycja = jedna nota prowizyjna (tylko rodzaj = 'ofwca')
export interface Rozliczenie {
  okres: Okres;
  ofwcaId: Id;
  ofwcaNazwa: string;
  liczbaTransakcji: number;
  sumaPodstawy: Kwota;
  kwota: Kwota;              // do wypłaty dla OFWCA
  // status noty = status całego miesiąca: PodsumowanieMiesiaca.status
}

// szkic        – liczony na bieżąco ze stawek w bazie (zmiana stawki zmienia kwoty)
// zatwierdzone – ZAMROŻONE: prowizje zapisane przy zatwierdzeniu; zmiana stawek ich nie
//                zmienia; importów za okres nie można dodać ani usunąć, a stawki użytej
//                w rozliczeniu – usunąć (409). Cofnięcie zatwierdzenia = znów szkic.
// Zatwierdzić można tylko miesiąc bez transakcji 'Do wyjaśnienia' (inaczej 422).
export type StatusRozliczenia = 'szkic' | 'zatwierdzone';

// Widok główny: ekran 'Rozliczenie miesiąca' – szkic liczony na bieżąco ze stawek w bazie,
// zatwierdzony – z prowizji zapisanych przy zatwierdzeniu
export interface PodsumowanieMiesiaca {
  okres: Okres;
  prowizjaTu: Kwota;         // suma prowizji TU ze wszystkich importów za okres
                             // (wszystkie transakcje, także właścicielki i pracownika)
  wyplatyOfwca: Kwota;       // suma not
  marza: Kwota;              // prowizjaTu - wyplatyOfwca
  rozliczenia: Rozliczenie[]; // tylko rodzaj = 'ofwca', posortowane po ofwcaNazwa
  status: StatusRozliczenia;
  dataZatwierdzenia: IsoDate | null; // null = szkic
  // PÓŹNIEJ: liczbaProblemow: number – transakcje do wyjaśnienia
}

// ============================================================
// Endpointy (etap 3). Prefiks /api. Odpowiedzi JSON w camelCase.
// ============================================================
// GET  /api/health                        -> { status: 'ok', baza: 'ok' }
// GET  /api/towarzystwa                   -> Towarzystwo[]
// GET  /api/produkty?towarzystwoId=       -> Produkt[]
// GET  /api/ofwca                         -> Ofwca[]
// GET  /api/stawki?ofwcaId=&produktId=    -> Stawka[]
// POST /api/stawki        body StawkaZapis -> 201 Stawka | 422 BladApi
// PUT  /api/stawki/{id}   body StawkaZapis -> Stawka     | 404 | 422 BladApi
// DELETE /api/stawki/{id}                  -> 204        | 404 | 409 (użyta w zatwierdzonym
//                                                                    rozliczeniu) BladApi
// GET  /api/importy                       -> ImportBatch[]   (najnowszy okres pierwszy)
// POST /api/importy  multipart: plik, towarzystwoId
//                                         -> 201 ImportBatch | 409 (ten sam plik albo okres
//                                            zatwierdzony) | 422 BladApi
// DELETE /api/importy/{id}                -> 204 (import i jego transakcje usunięte) | 404
//                                            | 409 (okres zatwierdzony) BladApi
// GET  /api/importy/{id}/transakcje       -> Transakcja[]    | 404 BladApi
// GET  /api/do-wyjasnienia                -> Transakcja[]    (tylko z problemami, ze wszystkich
//                                            importów; najnowszy okres pierwszy)
// GET  /api/podsumowanie/{okres}          -> PodsumowanieMiesiaca
//                                            | 404 (brak importów) | 422 (np. brak stawki)
// POST   /api/podsumowanie/{okres}/zatwierdzenie -> PodsumowanieMiesiaca (zatwierdzone)
//                                            | 404 (brak importów) | 409 (już zatwierdzone)
//                                            | 422 (transakcje do wyjaśnienia, zły okres)
// DELETE /api/podsumowanie/{okres}/zatwierdzenie -> 204 (znów szkic) | 404 (nie zatwierdzone)
