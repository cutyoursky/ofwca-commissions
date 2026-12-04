import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../api/api';
import { ImportBatch, Transakcja } from '../../api/models';
import { formatujKwote, wskazowkaProblemu } from '../../wspolne/format';
import { EkranDoWyjasnienia } from './do-wyjasnienia';

const BEZ_DATY: Transakcja = {
  id: 100,
  batchId: 4,
  nrPolisy: '000123-A',
  produktId: 20,
  ofwcaId: 30,
  dataSprzedazy: null,
  typPolisy: 'nowa',
  czyAc: false,
  czyKorekta: false,
  podstawa: 1000,
  prowizjaTu: 110,
  stawkaId: null,
  prowizjaOfwca: null,
  problemy: ['brak_daty'],
};

const SIERPIEN: ImportBatch = {
  id: 4,
  towarzystwoId: 10,
  okres: '2026-08',
  plikHash: 'x',
  liczbaTransakcji: 8,
  sumaPodstawy: 0,
  sumaProwizjiTu: 0,
  sumaKontrolnaRaportu: null,
};

function mockApi() {
  return {
    doWyjasnienia: vi.fn(() => of([BEZ_DATY])),
    importy: vi.fn(() => of([SIERPIEN])),
    towarzystwa: vi.fn(() => of([{ id: 10, nazwa: 'UNIQA', parserKey: 'uniqa_panel' }])),
    produkty: vi.fn(() => of([{ id: 20, towarzystwoId: 10, kodProduktu: 'CP TEST' }])),
    ofwca: vi.fn(() =>
      of([{ id: 30, imieNazwisko: 'Jan Testowy', aktywny: true, rodzaj: 'ofwca', aliasy: [] }]),
    ),
  };
}

async function utworz(api = mockApi()) {
  TestBed.configureTestingModule({
    imports: [EkranDoWyjasnienia],
    providers: [{ provide: ApiService, useValue: api }, provideRouter([])],
  });
  const fixture = TestBed.createComponent(EkranDoWyjasnienia);
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, el: fixture.nativeElement as HTMLElement };
}

const tekst = (el: Element | null) => (el?.textContent ?? '').replace(/\s+/g, ' ').trim();

describe('EkranDoWyjasnienia', () => {
  it('wiersz: okres, TU, polisa, produkt, OFWCA, data, podstawa, problem', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-problemu td')).map(tekst);
    expect(komorki.slice(0, 7)).toEqual([
      '2026-08',
      'UNIQA',
      '000123-A',
      'CP TEST',
      'Jan Testowy',
      '–',
      formatujKwote(1000).replace(/\s+/g, ' '),
    ]);
    expect(tekst(el.querySelector('tr.wiersz-problemu .opis-problemu'))).toBe(
      'Brak daty sprzedaży',
    );
  });

  it('wskazowka, co zrobic z problemem', async () => {
    const { el } = await utworz();
    expect(tekst(el.querySelector('tr.wiersz-problemu .wskazowka'))).toBe(
      wskazowkaProblemu('brak_daty'),
    );
  });

  it('link do transakcji importu', async () => {
    const { el } = await utworz();
    expect(el.querySelector('tr.wiersz-problemu a')?.getAttribute('href')).toBe(
      '/import/4/transakcje',
    );
  });

  it('licznik w naglowku', async () => {
    const { el } = await utworz();
    expect(tekst(el.querySelector('.licznik'))).toBe('1 transakcja bez prowizji');
  });

  it('brak problemow: komunikat, ze wszystko ma stawke', async () => {
    const api = mockApi();
    api.doWyjasnienia = vi.fn(() => of([]));
    const { el } = await utworz(api);
    expect(el.querySelector('table')).toBeNull();
    expect(tekst(el.querySelector('.wszystko-ok'))).toBe(
      'Wszystkie transakcje OFWCA mają stawkę i prowizję.',
    );
  });

  it('blad API pokazuje komunikat', async () => {
    const api = mockApi();
    api.doWyjasnienia = vi.fn(() => throwError(() => new HttpErrorResponse({ status: 0 })));
    const { el } = await utworz(api);
    expect(tekst(el.querySelector('.blad'))).toBe('Brak połączenia z serwerem API');
  });
});

describe('licznikTransakcji', () => {
  it('odmiana: 1 transakcja, 2-4 transakcje, 5+ transakcji, 22 transakcje, 12 transakcji', async () => {
    const { licznikTransakcji } = await import('./do-wyjasnienia');
    expect([1, 2, 4, 5, 12, 22, 25].map(licznikTransakcji)).toEqual([
      '1 transakcja',
      '2 transakcje',
      '4 transakcje',
      '5 transakcji',
      '12 transakcji',
      '22 transakcje',
      '25 transakcji',
    ]);
  });
});
