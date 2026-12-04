import { TestBed } from '@angular/core/testing';
import { MatDialog } from '@angular/material/dialog';
import { of } from 'rxjs';
import { ApiService } from '../../api/api';
import { Stawka } from '../../api/models';
import { FormularzStawki } from './formularz-stawki';
import { EkranStawki } from './stawki';

const DOWOLNA: Stawka = {
  id: 1,
  ofwcaId: 30,
  produktId: 20,
  typPolisy: null,
  czyAc: null,
  procent: 12.5,
  dataOd: '2026-01-01',
  dataDo: null,
  aneksRef: 'Aneks testowy 1',
};

function mockApi() {
  return {
    stawki: vi.fn(() => of([DOWOLNA])),
    ofwca: vi.fn(() =>
      of([
        { id: 30, imieNazwisko: 'Jan Testowy', aktywny: true, rodzaj: 'ofwca', aliasy: [] },
        { id: 31, imieNazwisko: 'Szefowa Testowa', aktywny: true, rodzaj: 'wlascicielka', aliasy: [] },
      ]),
    ),
    produkty: vi.fn(() => of([{ id: 20, towarzystwoId: 10, kodProduktu: 'CP TEST' }])),
    towarzystwa: vi.fn(() => of([{ id: 10, nazwa: 'UNIQA', parserKey: 'uniqa_panel' }])),
    usunStawke: vi.fn(() => of(undefined)),
  };
}

/** Okno dialogowe, ktore od razu "zamyka sie" z podanym wynikiem. */
function mockOkno(wynik: unknown) {
  return { open: vi.fn(() => ({ afterClosed: () => of(wynik) })) };
}

async function utworz(
  api = mockApi(),
  okno = mockOkno(undefined),
  zAdresu: { ofwcaId?: string; produktId?: string } = {},
) {
  TestBed.configureTestingModule({
    imports: [EkranStawki],
    providers: [{ provide: ApiService, useValue: api }],
  });
  TestBed.overrideProvider(MatDialog, { useValue: okno });
  const fixture = TestBed.createComponent(EkranStawki);
  for (const [nazwa, wartosc] of Object.entries(zAdresu)) {
    fixture.componentRef.setInput(nazwa, wartosc);
  }
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, okno, el: fixture.nativeElement as HTMLElement };
}

const tekst = (el: Element | null) => (el?.textContent ?? '').replace(/\s+/g, ' ').trim();

describe('EkranStawki', () => {
  it('na starcie wszystkie stawki (bez filtra)', async () => {
    const { api } = await utworz();
    expect(api.stawki).toHaveBeenCalledWith({});
  });

  it('wiersz: OFWCA, TU, produkt, typ i AC dowolne, procent, daty, aneks', async () => {
    const { el } = await utworz();
    const komorki = Array.from(el.querySelectorAll('tr.wiersz-stawki td')).map(tekst);
    expect(komorki.slice(0, 9)).toEqual([
      'Jan Testowy',
      'UNIQA',
      'CP TEST',
      'dowolny',
      'dowolne',
      '12,5%',
      '2026-01-01',
      'obowiązuje',
      'Aneks testowy 1',
    ]);
  });

  it('filtr OFWCA pokazuje tylko osoby z rodzajem ofwca', async () => {
    const { fixture } = await utworz();
    expect(fixture.componentInstance['osobyDoFiltra']().map((o) => o.id)).toEqual([30]);
  });

  it('zmiana filtra pobiera stawki z parametrami', async () => {
    const { fixture, api } = await utworz();

    fixture.componentInstance['ustawFiltr']({ ofwcaId: 30 });
    fixture.componentInstance['ustawFiltr']({ produktId: 20 });

    expect(api.stawki).toHaveBeenLastCalledWith({ ofwcaId: 30, produktId: 20 });
  });

  it('wyczyszczenie filtra usuwa parametr', async () => {
    const { fixture, api } = await utworz();

    fixture.componentInstance['ustawFiltr']({ ofwcaId: 30 });
    fixture.componentInstance['ustawFiltr']({ ofwcaId: undefined });

    expect(api.stawki).toHaveBeenLastCalledWith({});
  });

  it('dodaj: okno z osobami ofwca i produktami, po zapisie odswieza liste', async () => {
    const { fixture, api, okno } = await utworz(mockApi(), mockOkno(DOWOLNA));

    fixture.componentInstance['dodaj']();

    expect(okno.open).toHaveBeenCalledWith(
      FormularzStawki,
      expect.objectContaining({
        data: expect.objectContaining({
          osoby: [expect.objectContaining({ id: 30 })],
          produkty: [expect.objectContaining({ id: 20 })],
        }),
      }),
    );
    const [, opcje] = okno.open.mock.calls[0] as unknown as [unknown, { data: { stawka?: unknown } }];
    expect(opcje.data.stawka).toBeUndefined();
    expect(api.stawki).toHaveBeenCalledTimes(2);
  });

  it('anulowane okno nie odswieza listy', async () => {
    const { fixture, api } = await utworz(mockApi(), mockOkno(undefined));
    fixture.componentInstance['dodaj']();
    expect(api.stawki).toHaveBeenCalledTimes(1);
  });

  it('zmien: okno ze stawka do edycji', async () => {
    const { fixture, okno } = await utworz(mockApi(), mockOkno(DOWOLNA));

    fixture.componentInstance['zmien'](1);

    expect(okno.open).toHaveBeenCalledWith(
      FormularzStawki,
      expect.objectContaining({ data: expect.objectContaining({ stawka: DOWOLNA }) }),
    );
  });

  it('usun po potwierdzeniu: DELETE i odswiezenie', async () => {
    const { fixture, api } = await utworz();
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    fixture.componentInstance['usun'](1);

    expect(api.usunStawke).toHaveBeenCalledWith(1);
    expect(api.stawki).toHaveBeenCalledTimes(2);
  });

  it('usun anulowane: nic sie nie dzieje', async () => {
    const { fixture, api } = await utworz();
    vi.spyOn(window, 'confirm').mockReturnValue(false);

    fixture.componentInstance['usun'](1);

    expect(api.usunStawke).not.toHaveBeenCalled();
  });

  it('przyciski: Dodaj stawke oraz zmien / usun w wierszu', async () => {
    const { el } = await utworz();
    expect(el.querySelector('button.dodaj')?.textContent).toContain('Dodaj stawkę');
    const etykiety = Array.from(el.querySelectorAll('tr.wiersz-stawki button')).map((b) =>
      b.getAttribute('aria-label'),
    );
    expect(etykiety).toEqual(['Zmień stawkę', 'Usuń stawkę']);
  });

  it('filtr z adresu (?ofwcaId=&produktId=)', async () => {
    const { api } = await utworz(mockApi(), mockOkno(undefined), { ofwcaId: '30', produktId: '20' });
    expect(api.stawki).toHaveBeenCalledWith({ ofwcaId: 30, produktId: 20 });
    expect(api.stawki).toHaveBeenCalledTimes(1);
  });
});
