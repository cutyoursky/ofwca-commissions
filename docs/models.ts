// ============================================================
// models.ts – kontrakt danych: frontend <-> backend
// WERSJA ROBOCZA v0.2 – weryfikowana po każdym nowym parserze.
// Do czasu powstania frontendu leży w docs/models.ts
// Nazwy pól w camelCase (backend mapuje je ze snake_case)
// ============================================================

// ---------- Typy pomocnicze ----------
export type Id = number;
export type IsoDate = string;   // 'YYYY-MM-DD'
export type Okres = string;     // 'YYYY-MM' – miesiąc rozliczeniowy
export type Kwota = number;     // PLN; backend liczy na Decimal (ROUND_HALF_UP),
                                // zaokrągla do 0.01 KAŻDĄ transakcję,
                                // sumy = suma zaokrąglonych transakcji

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
// (nowy kod w raporcie -> nowy Produkt bez stawek -> 'brak_stawki')
export interface Produkt {
  id: Id;
  towarzystwoId: Id;
  kodProduktu: string;      // dokładnie jak w raporcie: 'PZU Auto OC', 'CP UNIQA'
  nazwa: string;            // czytelna nazwa, jak w aneksie
}

// ---------- Ludzie ----------
export interface Ofwca {
  id: Id;
  imieNazwisko: string;
  aktywny: boolean;
  czyWlascicielka: boolean;  // true -> brak stawek i noty, cała prowizja TU zostaje u niej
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

export interface Stawka {
  id: Id;
  ofwcaId: Id;
  produktId: Id;            // produkt należy do TU, więc TU jest już znane
  typPolisy: TypPolisy | null; // null = ta sama stawka dla nowej i wznowienia
  procent: number;          // 0.11 = 11%
  dataOd: IsoDate;
  dataDo: IsoDate | null;   // null = obowiązuje nadal
  aneksRef: string;         // np. 'Aneks 3 z 2026-05-01'
}

// ---------- Import raportu ----------
export type StatusImportu = 'wczytany' | 'do_wyjasnienia' | 'gotowy';

export interface ImportBatch {
  id: Id;
  towarzystwoId: Id;
  okres: Okres;              // miesiąc, ZA KTÓRY jest raport TU – wszystkie transakcje
                             // z raportu idą do tego okresu, niezależnie od dat polis
  nazwaPliku: string;
  plikHash: string;          // blokuje ponowny import tego samego pliku
  dataImportu: IsoDate;
  liczbaTransakcji: number;
  sumaPodstawy: Kwota;
  sumaProwizjiTu: Kwota;                // policzona z wierszy
  sumaKontrolnaRaportu: Kwota | null;   // odczytana z nagłówka raportu ('Do wypłaty')
  status: StatusImportu;
}

// ---------- Transakcja = jeden wiersz z raportu ----------
export type ProblemTransakcji =
  | 'brak_ofwca'
  | 'brak_stawki';

export interface Transakcja {
  id: Id;
  batchId: Id;
  nrPolisy: string;          // string! numery mają myślniki i zera wiodące
  produktId: Id;             // zawsze znany (nowy kod -> nowy Produkt)
  dataSprzedazy: IsoDate | null; // data zawarcia polisy -> wybiera stawkę
                                 // null = raport TU nie podaje daty
  typPolisy: TypPolisy | null;   // null = raport TU nie rozróżnia
  czyKorekta: boolean;       // zwrot / anulacja / zmiana; typPolisy zostaje ten sam,
                             // więc korekta dostaje stawkę pierwotnej polisy

  podstawa: Kwota;           // PODSTAWA NALICZENIA prowizji OFWCA; może być ujemna.
                             // Każdy parser decyduje, która kolumna raportu nią jest
                             // (UNIQA: inkaso, PZU: kwota inkaso, WARTA: do ustalenia)
  prowizjaTu: Kwota | null;  // ile TU zapłaciło agencji za ten wiersz

  // wynik przypisania (null = nie udało się -> trafia do 'problemy')
  ofwcaId: Id | null;
  stawkaId: Id | null;
  prowizjaOfwca: Kwota | null; // round(podstawa * stawka.procent, 2); dla właścicielki = null

  problemy: ProblemTransakcji[];
}

// ---------- Rozliczenie miesiąca ----------
export type StatusRozliczenia = 'szkic' | 'zatwierdzone';

// Jedna pozycja = jedna nota prowizyjna
export interface Rozliczenie {
  okres: Okres;
  ofwcaId: Id;
  ofwcaNazwa: string;
  liczbaTransakcji: number;
  sumaPodstawy: Kwota;
  kwota: Kwota;              // do wypłaty dla OFWCA
  status: StatusRozliczenia; // 'zatwierdzone' = ZAMROŻONE: późniejsza zmiana stawek
                             // ani ponowny import nie zmieniają kwot
  dataZatwierdzenia: IsoDate | null;
}

// Widok główny: ekran 'Rozliczenie miesiąca'
export interface PodsumowanieMiesiaca {
  okres: Okres;
  prowizjaTu: Kwota;         // suma wpływów od wszystkich TU
  wyplatyOfwca: Kwota;       // suma not (bez właścicielki)
  marza: Kwota;              // prowizjaTu - wyplatyOfwca
  liczbaProblemow: number;   // transakcje do wyjaśnienia
  rozliczenia: Rozliczenie[]; // tylko OFWCA z czyWlascicielka = false
}
