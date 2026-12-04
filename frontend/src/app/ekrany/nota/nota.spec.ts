import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../api/api';
import { PodsumowanieMiesiaca } from '../../api/models';
import { formatujKwote } from '../../wspolne/format';
import { EkranNota } from './nota';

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
  return { podsumowanie: vi.fn(() => of(PODSUMOWANIE)) };
}

async function utworz(api = mockApi(), ofwcaId = '30') {
  TestBed.configureTestingModule({
    imports: [EkranNota],
    providers: [{ provide: ApiService, useValue: api }, provideRouter([])],
  });
  const fixture = TestBed.createComponent(EkranNota);
  fixture.componentRef.setInput('okres', '2026-08');
  fixture.componentRef.setInput('ofwcaId', ofwcaId);
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, el: fixture.nativeElement as HTMLElement };
}

const tekst = (el: Element | null) => (el?.textContent ?? '').replace(/\s+/g, ' ').trim();
const kwota = (n: number) => formatujKwote(n).replace(/\s+/g, ' ');

describe('EkranNota', () => {
  it('pobiera podsumowanie okresu z trasy', async () => {
    const { api } = await utworz();
    expect(api.podsumowanie).toHaveBeenCalledWith('2026-08');
  });

  it('naglowek: OFWCA i okres slownie', async () => {
    const { el } = await utworz();
    expect(tekst(el.querySelector('.nota h1'))).toBe('Nota prowizyjna – sierpień 2026');
    expect(tekst(el.querySelector('.nota .odbiorca'))).toBe('Jan Testowy');
  });

  it('pozycje noty: transakcje, podstawa, do wyplaty', async () => {
    const { el } = await utworz();
    const wartosci = Array.from(el.querySelectorAll('.nota dd')).map(tekst);
    expect(wartosci).toEqual(['3', kwota(5000), kwota(600)]);
  });

  it('drukuj wola window.print', async () => {
    const { fixture } = await utworz();
    const drukuj = vi.spyOn(window, 'print').mockImplementation(() => undefined);
    fixture.componentInstance['drukuj']();
    expect(drukuj).toHaveBeenCalled();
  });

  it('powrot do rozliczenia tego samego okresu', async () => {
    const { el } = await utworz();
    expect(el.querySelector('a.powrot')?.getAttribute('href')).toBe('/rozliczenie?okres=2026-08');
  });

  it('osoba bez noty w okresie: komunikat', async () => {
    const { el } = await utworz(mockApi(), '99');
    expect(tekst(el.querySelector('.blad'))).toBe('Brak noty dla tej osoby w okresie 2026-08');
    expect(el.querySelector('.nota')).toBeNull();
  });

  it('blad API (422) pokazuje komunikat', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() =>
      throwError(() => new HttpErrorResponse({ status: 422, error: { detail: 'Brak stawki' } })),
    );
    const { el } = await utworz(api);
    expect(tekst(el.querySelector('.blad'))).toBe('Brak stawki');
  });

  it('szkic: nota informuje, ze kwota moze sie zmienic', async () => {
    const { el } = await utworz();
    expect(tekst(el.querySelector('.nota .status-noty'))).toBe(
      'Szkic – rozliczenie niezatwierdzone, kwota może się jeszcze zmienić',
    );
  });

  it('zatwierdzone: nota z data zatwierdzenia', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() =>
      of({ ...PODSUMOWANIE, status: 'zatwierdzone' as const, dataZatwierdzenia: '2026-09-05' }),
    );
    const { el } = await utworz(api);
    expect(tekst(el.querySelector('.nota .status-noty'))).toBe('Rozliczenie zatwierdzone 2026-09-05');
  });
});
