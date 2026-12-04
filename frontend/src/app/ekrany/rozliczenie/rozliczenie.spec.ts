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

const ZATWIERDZONE: PodsumowanieMiesiaca = {
  ...PODSUMOWANIE,
  status: 'zatwierdzone',
  dataZatwierdzenia: '2026-09-05',
};

function mockApi() {
  return {
    // dwa importy za sierpien (dwa TU) i jeden za lipiec; API: najnowszy okres pierwszy
    importy: vi.fn(() => of([batch(3, '2026-08'), batch(2, '2026-08'), batch(1, '2026-07')])),
    podsumowanie: vi.fn(() => of(PODSUMOWANIE)),
    zatwierdz: vi.fn(() => of(ZATWIERDZONE)),
    cofnijZatwierdzenie: vi.fn(() => of(undefined)),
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

  it('szkic: status i przycisk Zatwierdz, bez Cofnij', async () => {
    const { el } = await utworz();
    expect(tekst(el.querySelector('.status'))).toBe('Szkic – kwoty liczone na bieżąco ze stawek');
    expect(el.querySelector('button.zatwierdz')).not.toBeNull();
    expect(el.querySelector('button.cofnij')).toBeNull();
  });

  it('zatwierdzone: status z data i przycisk Cofnij, bez Zatwierdz', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() => of(ZATWIERDZONE));
    const { el } = await utworz(api);
    expect(tekst(el.querySelector('.status'))).toBe('Zatwierdzone 2026-09-05 – kwoty zamrożone');
    expect(el.querySelector('button.cofnij')).not.toBeNull();
    expect(el.querySelector('button.zatwierdz')).toBeNull();
  });

  it('zatwierdz po potwierdzeniu: POST i nowy stan z odpowiedzi', async () => {
    const { fixture, api } = await utworz();
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    fixture.componentInstance['zatwierdz']();

    expect(api.zatwierdz).toHaveBeenCalledWith('2026-08');
    expect(fixture.componentInstance['podsumowanie']()?.status).toBe('zatwierdzone');
  });

  it('zatwierdz anulowane: nic sie nie dzieje', async () => {
    const { fixture, api } = await utworz();
    vi.spyOn(window, 'confirm').mockReturnValue(false);
    fixture.componentInstance['zatwierdz']();
    expect(api.zatwierdz).not.toHaveBeenCalled();
  });

  it('zatwierdz z problemami (422): komunikat, link do Do wyjasnienia', async () => {
    const api = mockApi();
    api.zatwierdz = vi.fn(() =>
      throwError(
        () =>
          new HttpErrorResponse({ status: 422, error: { detail: '1 transakcja do wyjaśnienia' } }),
      ),
    );
    const { fixture, el } = await utworz(api);
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    fixture.componentInstance['zatwierdz']();
    fixture.detectChanges();

    expect(tekst(el.querySelector('.blad p'))).toBe('1 transakcja do wyjaśnienia');
    expect(el.querySelector('.blad a')?.getAttribute('href')).toBe('/do-wyjasnienia');
  });

  it('cofnij po potwierdzeniu: DELETE i ponowne pobranie podsumowania', async () => {
    const api = mockApi();
    api.podsumowanie = vi.fn(() => of(ZATWIERDZONE));
    const { fixture } = await utworz(api);
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    fixture.componentInstance['cofnij']();

    expect(api.cofnijZatwierdzenie).toHaveBeenCalledWith('2026-08');
    expect(api.podsumowanie).toHaveBeenCalledTimes(2);
  });
});
