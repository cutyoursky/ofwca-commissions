import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../api/api';
import { Stawka } from '../../api/models';
import { DaneFormularza, FormularzStawki } from './formularz-stawki';

const OSOBY = [
  { id: 30, imieNazwisko: 'Jan Testowy', aktywny: true, rodzaj: 'ofwca' as const, aliasy: [] },
];
const PRODUKTY = [{ id: 20, towarzystwoId: 10, kodProduktu: 'CP TEST' }];

const ISTNIEJACA: Stawka = {
  id: 5,
  ofwcaId: 30,
  produktId: 20,
  typPolisy: 'wznowienie',
  czyAc: false,
  procent: 9,
  dataOd: '2026-01-01',
  dataDo: null,
  aneksRef: 'ANEKS-1',
};

function utworz(dane: Partial<DaneFormularza> = {}, api = mockApi()) {
  const dialog = { close: vi.fn() };
  TestBed.configureTestingModule({
    imports: [FormularzStawki],
    providers: [
      { provide: ApiService, useValue: api },
      { provide: MatDialogRef, useValue: dialog },
      {
        provide: MAT_DIALOG_DATA,
        useValue: { osoby: OSOBY, produkty: PRODUKTY, nazwyTu: new Map([[10, 'UNIQA']]), ...dane },
      },
    ],
  });
  const fixture = TestBed.createComponent(FormularzStawki);
  fixture.detectChanges();
  const komponent = fixture.componentInstance;
  return { fixture, komponent, api, dialog, el: fixture.nativeElement as HTMLElement };
}

function mockApi() {
  return {
    dodajStawke: vi.fn((d) => of({ id: 99, ...d })),
    zmienStawke: vi.fn((id, d) => of({ id, ...d })),
  };
}

describe('FormularzStawki', () => {
  it('nowa stawka: zapis wysyla StawkaZapis i zamyka okno', () => {
    const { komponent, api, dialog } = utworz();
    komponent['formularz'].setValue({
      ofwcaId: 30,
      produktId: 20,
      typPolisy: null,
      czyAc: true,
      procent: 12.5,
      dataOd: '2026-01-01',
      dataDo: '',
      aneksRef: 'ANEKS-2',
    });

    komponent['zapisz']();

    expect(api.dodajStawke).toHaveBeenCalledWith({
      ofwcaId: 30,
      produktId: 20,
      typPolisy: null,
      czyAc: true,
      procent: 12.5,
      dataOd: '2026-01-01',
      dataDo: null,
      aneksRef: 'ANEKS-2',
    });
    expect(dialog.close).toHaveBeenCalledWith(expect.objectContaining({ id: 99 }));
  });

  it('edycja: formularz wypelniony stawka, zapis wola PUT z id', () => {
    const { komponent, api } = utworz({ stawka: ISTNIEJACA });
    expect(komponent['formularz'].getRawValue()).toEqual({
      ofwcaId: 30,
      produktId: 20,
      typPolisy: 'wznowienie',
      czyAc: false,
      procent: 9,
      dataOd: '2026-01-01',
      dataDo: '',
      aneksRef: 'ANEKS-1',
    });

    komponent['formularz'].patchValue({ dataDo: '2026-05-31' });
    komponent['zapisz']();

    const { id, ...bezId } = ISTNIEJACA;
    expect(api.zmienStawke).toHaveBeenCalledWith(id, { ...bezId, dataDo: '2026-05-31' });
  });

  it('wartosci wstepne (z ekranu Do wyjasnienia)', () => {
    const { komponent } = utworz({ wstepne: { ofwcaId: 30, produktId: 20, dataOd: '2026-08-01' } });
    const v = komponent['formularz'].getRawValue();
    expect([v.ofwcaId, v.produktId, v.dataOd]).toEqual([30, 20, '2026-08-01']);
  });

  it('niepelny formularz: brak wywolania API', () => {
    const { komponent, api } = utworz();
    komponent['zapisz']();
    expect(api.dodajStawke).not.toHaveBeenCalled();
    expect(komponent['formularz'].touched).toBe(true);
  });

  it('procent spoza zakresu: formularz niewazny', () => {
    const { komponent } = utworz({ stawka: ISTNIEJACA });
    komponent['formularz'].patchValue({ procent: 0 });
    expect(komponent['formularz'].controls.procent.invalid).toBe(true);
    komponent['formularz'].patchValue({ procent: 101 });
    expect(komponent['formularz'].controls.procent.invalid).toBe(true);
  });

  it('blad API (422) zostaje w oknie z komunikatem', () => {
    const api = mockApi();
    api.zmienStawke = vi.fn(() =>
      throwError(
        () => new HttpErrorResponse({ status: 422, error: { detail: 'Stawka nakłada się' } }),
      ),
    );
    const { fixture, komponent, dialog, el } = utworz({ stawka: ISTNIEJACA }, api);

    komponent['zapisz']();
    fixture.detectChanges();

    expect(el.querySelector('.blad')?.textContent?.trim()).toBe('Stawka nakłada się');
    expect(dialog.close).not.toHaveBeenCalled();
  });

  it('tytul: nowa / zmiana stawki', () => {
    expect(utworz().el.querySelector('h2')?.textContent?.trim()).toBe('Nowa stawka');
    TestBed.resetTestingModule();
    expect(utworz({ stawka: ISTNIEJACA }).el.querySelector('h2')?.textContent?.trim()).toBe(
      'Zmiana stawki',
    );
  });
});
