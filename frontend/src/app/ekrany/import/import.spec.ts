import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../api/api';
import { ImportBatch } from '../../api/models';
import { EkranImport } from './import';

const SIERPIEN: ImportBatch = {
  id: 1,
  towarzystwoId: 10,
  okres: '2026-08',
  plikHash: 'abc',
  liczbaTransakcji: 7,
  sumaPodstawy: 9000,
  sumaProwizjiTu: 809.25,
  sumaKontrolnaRaportu: 809.25,
};

function mockApi() {
  return {
    towarzystwa: vi.fn(() => of([{ id: 10, nazwa: 'UNIQA', parserKey: 'uniqa_panel' }])),
    importy: vi.fn(() => of([SIERPIEN])),
    importuj: vi.fn(() => of(SIERPIEN)),
    usunImport: vi.fn(() => of(undefined)),
  };
}

async function utworz(api = mockApi()) {
  TestBed.configureTestingModule({
    imports: [EkranImport],
    providers: [
      { provide: ApiService, useValue: api },
      provideRouter([]),
    ],
  });
  const fixture = TestBed.createComponent(EkranImport);
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, el: fixture.nativeElement as HTMLElement };
}

const tekst = (el: Element | null) => (el?.textContent ?? '').replace(/\s+/g, ' ').trim();

describe('EkranImport', () => {
  it('tabela importow: okres, nazwa TU, liczba transakcji', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-importu td')).map(tekst);
    expect(komorki.slice(0, 3)).toEqual(['2026-08', 'UNIQA', '7']);
  });

  it('jedno TU jest wybrane od razu', async () => {
    const { fixture } = await utworz();
    expect(fixture.componentInstance['wybraneTu']()).toBe(10);
  });

  it('import wysyla plik i TU, potem odswieza liste', async () => {
    const { fixture, api } = await utworz();
    const plik = new File(['x'], 'raport.xlsx');
    fixture.componentInstance['plik'].set(plik);

    fixture.componentInstance['importuj']();

    expect(api.importuj).toHaveBeenCalledWith(plik, 10);
    expect(api.importy).toHaveBeenCalledTimes(2);
    expect(fixture.componentInstance['plik']()).toBeNull();
  });

  it('blad importu (422) pokazuje komunikat z API', async () => {
    const api = mockApi();
    api.importuj = vi.fn(() =>
      throwError(
        () => new HttpErrorResponse({ status: 422, error: { detail: 'Nieznane aliasy: X' } }),
      ),
    );
    const { fixture, el } = await utworz(api);
    fixture.componentInstance['plik'].set(new File(['x'], 'raport.xlsx'));

    fixture.componentInstance['importuj']();
    fixture.detectChanges();

    expect(tekst(el.querySelector('.blad'))).toBe('Nieznane aliasy: X');
  });

  it('usuwanie po potwierdzeniu wola DELETE i odswieza liste', async () => {
    const { fixture, api } = await utworz();
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    fixture.componentInstance['usun'](SIERPIEN);

    expect(api.usunImport).toHaveBeenCalledWith(1);
    expect(api.importy).toHaveBeenCalledTimes(2);
  });

  it('usuwanie anulowane nic nie robi', async () => {
    const { fixture, api } = await utworz();
    vi.spyOn(window, 'confirm').mockReturnValue(false);

    fixture.componentInstance['usun'](SIERPIEN);

    expect(api.usunImport).not.toHaveBeenCalled();
  });

  it('link do transakcji importu', async () => {
    const { el } = await utworz();
    expect(el.querySelector('tr.wiersz-importu a')?.getAttribute('href')).toBe(
      '/import/1/transakcje',
    );
  });
});
