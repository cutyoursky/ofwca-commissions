import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { ApiService } from '../../api/api';
import { Stawka } from '../../api/models';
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
  };
}

async function utworz(api = mockApi()) {
  TestBed.configureTestingModule({
    imports: [EkranStawki],
    providers: [{ provide: ApiService, useValue: api }],
  });
  const fixture = TestBed.createComponent(EkranStawki);
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, api, el: fixture.nativeElement as HTMLElement };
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
    expect(komorki).toEqual([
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
});
