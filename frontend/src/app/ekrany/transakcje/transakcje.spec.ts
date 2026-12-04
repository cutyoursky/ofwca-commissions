import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../api/api';
import { Transakcja } from '../../api/models';
import { formatujKwote } from '../../wspolne/format';
import { EkranTransakcje } from './transakcje';

const KOREKTA: Transakcja = {
  id: 100,
  batchId: 4,
  nrPolisy: '000123-A',
  produktId: 20,
  ofwcaId: 30,
  dataSprzedazy: '2026-07-15',
  typPolisy: 'wznowienie',
  czyAc: true,
  czyKorekta: true,
  podstawa: -50,
  prowizjaTu: -5,
  stawkaId: 7,
  prowizjaOfwca: -4.5,
  problemy: [],
};

function mockApi() {
  return {
    transakcje: vi.fn(() => of([KOREKTA])),
    produkty: vi.fn(() => of([{ id: 20, towarzystwoId: 10, kodProduktu: 'CP TEST' }])),
    ofwca: vi.fn(() =>
      of([{ id: 30, imieNazwisko: 'Jan Testowy', aktywny: true, rodzaj: 'ofwca', aliasy: [] }]),
    ),
    importy: vi.fn(() =>
      of([
        {
          id: 4,
          towarzystwoId: 10,
          okres: '2026-08',
          plikHash: 'x',
          liczbaTransakcji: 1,
          sumaPodstawy: -50,
          sumaProwizjiTu: -5,
          sumaKontrolnaRaportu: null,
        },
      ]),
    ),
  };
}

async function utworz(api = mockApi()) {
  TestBed.configureTestingModule({
    imports: [EkranTransakcje],
    providers: [{ provide: ApiService, useValue: api }, provideRouter([])],
  });
  const fixture = TestBed.createComponent(EkranTransakcje);
  fixture.componentRef.setInput('id', '4');
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, el: fixture.nativeElement as HTMLElement };
}

const tekst = (el: Element | null) => (el?.textContent ?? '').replace(/\s+/g, ' ').trim();
const kwota = (n: number) => formatujKwote(n).replace(/\s+/g, ' ');

describe('EkranTransakcje', () => {
  it('pobiera transakcje importu z parametru trasy', async () => {
    const { api } = await utworz();
    expect(api.transakcje).toHaveBeenCalledWith(4);
  });

  it('naglowek z okresem importu', async () => {
    const { el } = await utworz();
    expect(tekst(el.querySelector('h1'))).toBe('Transakcje importu za 2026-08');
  });

  it('wiersz: polisa, kod produktu, nazwa OFWCA, data, typ, AC, korekta', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-transakcji td')).map(tekst);
    expect(komorki.slice(0, 7)).toEqual([
      '000123-A',
      'CP TEST',
      'Jan Testowy',
      '2026-07-15',
      'wznowienie',
      'tak',
      'tak',
    ]);
  });

  it('kwoty podstawy i prowizji TU sformatowane, ujemne dla korekty', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-transakcji td')).map(tekst);
    const norm = (s: string) => s.replace(/\s+/g, ' ');
    expect(komorki.slice(7, 9)).toEqual([norm(formatujKwote(-50)), norm(formatujKwote(-5))]);
  });

  it('prowizja OFWCA i brak problemu', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-transakcji td')).map(tekst);
    expect(komorki.slice(9, 11)).toEqual([kwota(-4.5), '']);
    expect(el.querySelector('tr.wiersz-transakcji.problem')).toBeNull();
  });

  it('transakcja z problemem: opis problemu, kreska zamiast prowizji, wiersz wyrozniony', async () => {
    const api = mockApi();
    api.transakcje = vi.fn(() =>
      of([{ ...KOREKTA, stawkaId: null, prowizjaOfwca: null, problemy: ['brak_stawki' as const] }]),
    );
    const { el } = await utworz(api);
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-transakcji td')).map(tekst);
    expect(komorki.slice(9, 11)).toEqual(['–', 'Brak stawki']);
    expect(el.querySelector('tr.wiersz-transakcji.problem')).not.toBeNull();
  });

  it('brak importu (404) pokazuje komunikat', async () => {
    const api = mockApi();
    api.transakcje = vi.fn(() =>
      throwError(
        () => new HttpErrorResponse({ status: 404, error: { detail: 'Nie ma takiego importu' } }),
      ),
    );
    const { el } = await utworz(api);
    expect(tekst(el.querySelector('.blad'))).toBe('Nie ma takiego importu');
  });
});
