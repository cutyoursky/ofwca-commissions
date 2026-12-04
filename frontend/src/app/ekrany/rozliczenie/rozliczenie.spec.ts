import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../api/api';
import { ImportBatch, PodsumowanieMiesiaca } from '../../api/models';
import { formatujKwote } from '../../wspolne/format';
import { EkranRozliczenie } from './rozliczenie';

function batch(id: number, okres: string): ImportBatch {
  return {
    id,
    towarzystwoId: 10,
    okres,
    plikHash: `h${id}`,
    liczbaTransakcji: 1,
    sumaPodstawy: 0,
    sumaProwizjiTu: 0,
    sumaKontrolnaRaportu: null,
  };
}

const PODSUMOWANIE: PodsumowanieMiesiaca = {
  okres: '2026-08',
  prowizjaTu: 1000,
  wyplatyOfwca: 600,
  marza: 400,
  status: 'szkic',
  dataZatwierdzenia: null,
  rozliczenia: [
    {
      okres: '2026-08',
      ofwcaId: 30,
      ofwcaNazwa: 'Jan Testowy',
      liczbaTransakcji: 3,
      sumaPodstawy: 5000,
      kwota: 600,
    },
  ],
};

function mockApi() {
  return {
    // dwa importy za sierpien (dwa TU) i jeden za lipiec; API: najnowszy okres pierwszy
    importy: vi.fn(() => of([batch(3, '2026-08'), batch(2, '2026-08'), batch(1, '2026-07')])),
    podsumowanie: vi.fn(() => of(PODSUMOWANIE)),
  };
}

async function utworz(api = mockApi(), okres?: string) {
  TestBed.configureTestingModule({
    imports: [EkranRozliczenie],
    providers: [{ provide: ApiService, useValue: api }, provideRouter([])],
  });
  const fixture = TestBed.createComponent(EkranRozliczenie);
  if (okres) {
    fixture.componentRef.setInput('okres', okres);
  }
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, el: fixture.nativeElement as HTMLElement };
}

const tekst = (el: Element | null) => (el?.textContent ?? '').replace(/\s+/g, ' ').trim();
const kwota = (n: number) => formatujKwote(n).replace(/\s+/g, ' ');

describe('EkranRozliczenie', () => {
  it('lista okresow bez powtorzen, najnowszy pierwszy', async () => {
    const { fixture } = await utworz();
    expect(fixture.componentInstance['okresy']()).toEqual(['2026-08', '2026-07']);
  });

  it('domyslnie podsumowanie najnowszego okresu', async () => {
    const { api } = await utworz();
    expect(api.podsumowanie).toHaveBeenCalledWith('2026-08');
  });

  it('okres z adresu (?okres=) ma pierwszenstwo', async () => {
    const { api } = await utworz(mockApi(), '2026-07');
    expect(api.podsumowanie).toHaveBeenCalledWith('2026-07');
    expect(api.podsumowanie).not.toHaveBeenCalledWith('2026-08');
  });

  it('kafelki: prowizja TU, wyplaty OFWCA, marza', async () => {
    const { el } = await utworz();
    const kafelki = Array.from(el.querySelectorAll('.kafelek .wartosc')).map(tekst);
    expect(kafelki).toEqual([kwota(1000), kwota(600), kwota(400)]);
  });

  it('wiersz noty: OFWCA, transakcje, podstawa, do wyplaty, link do noty', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-noty td')).map(tekst);
    expect(komorki.slice(0, 4)).toEqual(['Jan Testowy', '3', kwota(5000), kwota(600)]);
    expect(el.querySelector('tr.wiersz-noty a')?.getAttribute('href')).toBe(
      '/rozliczenie/2026-08/nota/30',
    );
  });

  it('zmiana okresu pobiera nowe podsumowanie', async () => {
    const { fixture, api } = await utworz();
    fixture.componentInstance['wybierzOkres']('2026-07');
    expect(api.podsumowanie).toHaveBeenLastCalledWith('2026-07');
  });

  it('brak stawki (422) pokazuje komunikat i chowa kafelki', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() =>
      throwError(
        () =>
          new HttpErrorResponse({ status: 422, error: { detail: 'Brak stawki dla Jan Testowy' } }),
      ),
    );
    const { el } = await utworz(api);
    expect(tekst(el.querySelector('.blad p'))).toBe('Brak stawki dla Jan Testowy');
    expect(el.querySelector('.kafelek')).toBeNull();
  });

  it('blad 422: link do ekranu Do wyjasnienia', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() =>
      throwError(() => new HttpErrorResponse({ status: 422, error: { detail: 'Brak stawki' } })),
    );
    const { el } = await utworz(api);
    expect(el.querySelector('.blad a')?.getAttribute('href')).toBe('/do-wyjasnienia');
  });

  it('inny blad (404): bez linku do Do wyjasnienia', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() =>
      throwError(() => new HttpErrorResponse({ status: 404, error: { detail: 'Brak importów' } })),
    );
    const { el } = await utworz(api);
    expect(el.querySelector('.blad a')).toBeNull();
  });

  it('brak importow: informacja zamiast podsumowania', async () => {
    const api = mockApi();
    api.importy = vi.fn(() => of([]));
    const { el } = await utworz(api);
    expect(api.podsumowanie).not.toHaveBeenCalled();
    expect(tekst(el.querySelector('.pusto'))).toContain('Brak importów');
  });
});
