import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  Id,
  ImportBatch,
  Ofwca,
  Okres,
  PodsumowanieMiesiaca,
  Produkt,
  Stawka,
  StawkaZapis,
  Towarzystwo,
  Transakcja,
} from './models';

/** Jedno miejsce z wywolaniami API (endpointy z docs/models.ts). Ekrany nie uzywaja HttpClient. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  towarzystwa(): Observable<Towarzystwo[]> {
    return this.http.get<Towarzystwo[]>('/api/towarzystwa');
  }

  produkty(towarzystwoId?: Id): Observable<Produkt[]> {
    return this.http.get<Produkt[]>('/api/produkty', {
      params: parametry({ towarzystwoId }),
    });
  }

  ofwca(): Observable<Ofwca[]> {
    return this.http.get<Ofwca[]>('/api/ofwca');
  }

  stawki(filtr: { ofwcaId?: Id; produktId?: Id } = {}): Observable<Stawka[]> {
    return this.http.get<Stawka[]>('/api/stawki', { params: parametry(filtr) });
  }

  dodajStawke(dane: StawkaZapis): Observable<Stawka> {
    return this.http.post<Stawka>('/api/stawki', dane);
  }

  zmienStawke(id: Id, dane: StawkaZapis): Observable<Stawka> {
    return this.http.put<Stawka>(`/api/stawki/${id}`, dane);
  }

  usunStawke(id: Id): Observable<void> {
    return this.http.delete<void>(`/api/stawki/${id}`);
  }

  importy(): Observable<ImportBatch[]> {
    return this.http.get<ImportBatch[]>('/api/importy');
  }

  importuj(plik: File, towarzystwoId: Id): Observable<ImportBatch> {
    const dane = new FormData();
    dane.append('plik', plik, plik.name);
    dane.append('towarzystwoId', String(towarzystwoId));
    return this.http.post<ImportBatch>('/api/importy', dane);
  }

  usunImport(id: Id): Observable<void> {
    return this.http.delete<void>(`/api/importy/${id}`);
  }

  transakcje(importId: Id): Observable<Transakcja[]> {
    return this.http.get<Transakcja[]>(`/api/importy/${importId}/transakcje`);
  }

  /** Transakcje z problemem ze stawka (wszystkie importy, najnowszy okres pierwszy) */
  doWyjasnienia(): Observable<Transakcja[]> {
    return this.http.get<Transakcja[]>('/api/do-wyjasnienia');
  }

  podsumowanie(okres: Okres): Observable<PodsumowanieMiesiaca> {
    return this.http.get<PodsumowanieMiesiaca>(`/api/podsumowanie/${okres}`);
  }

  /** Zamraza rozliczenie miesiaca; zwraca podsumowanie ze statusem 'zatwierdzone'. */
  zatwierdz(okres: Okres): Observable<PodsumowanieMiesiaca> {
    return this.http.post<PodsumowanieMiesiaca>(`/api/podsumowanie/${okres}/zatwierdzenie`, null);
  }

  cofnijZatwierdzenie(okres: Okres): Observable<void> {
    return this.http.delete<void>(`/api/podsumowanie/${okres}/zatwierdzenie`);
  }
}

function parametry(wartosci: Record<string, number | undefined>): HttpParams {
  let params = new HttpParams();
  for (const [klucz, wartosc] of Object.entries(wartosci)) {
    if (wartosc !== undefined) {
      params = params.set(klucz, String(wartosc));
    }
  }
  return params;
}

/** Komunikat dla uzytkownika z bledu HTTP: detail z BladApi albo opis statusu. */
export function komunikatBledu(blad: unknown): string {
  if (!(blad instanceof HttpErrorResponse)) {
    return 'Nieoczekiwany błąd';
  }
  const detail = blad.error?.detail;
  if (typeof detail === 'string') {
    return detail;
  }
  if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
    return detail[0].msg;
  }
  if (blad.status === 0) {
    return 'Brak połączenia z serwerem API';
  }
  return `Błąd serwera (${blad.status})`;
}
