import {
  KwotaPipe,
  formatujKwote,
  formatujOkres,
  formatujProcent,
  opisProblemu,
  wskazowkaProblemu,
} from './format';

// Intl wstawia twarde spacje; w testach porownujemy po zamianie na zwykle
const zwykleSpacje = (s: string) => s.replace(/\s/g, ' ');

describe('formatujKwote', () => {
  it('zlote z groszami i separatorem tysiecy', () => {
    expect(zwykleSpacje(formatujKwote(1234.5))).toBe('1 234,50 zł');
  });

  it('kwota ujemna (korekta)', () => {
    expect(zwykleSpacje(formatujKwote(-12.3))).toBe('-12,30 zł');
  });

  it('null -> kreska', () => {
    expect(formatujKwote(null)).toBe('–');
  });

  it('pipe kwota uzywa tej samej funkcji', () => {
    expect(new KwotaPipe().transform(809.25)).toBe(formatujKwote(809.25));
  });
});

describe('formatujProcent', () => {
  it('liczba calkowita', () => {
    expect(zwykleSpacje(formatujProcent(9))).toBe('9%');
  });

  it('ulamek z przecinkiem', () => {
    expect(zwykleSpacje(formatujProcent(12.5))).toBe('12,5%');
  });
});

describe('formatujOkres', () => {
  it('YYYY-MM -> nazwa miesiaca i rok', () => {
    expect(formatujOkres('2026-08')).toBe('sierpień 2026');
  });

  it('styczen (miesiac 01)', () => {
    expect(formatujOkres('2027-01')).toBe('styczeń 2027');
  });
});

describe('opisProblemu', () => {
  it('kazdy problem ma opis po polsku', () => {
    expect(opisProblemu('brak_stawki')).toBe('Brak stawki');
    expect(opisProblemu('brak_daty')).toBe('Brak daty sprzedaży');
    expect(opisProblemu('kilka_stawek')).toBe('Kilka pasujących stawek');
  });

  it('kazdy problem ma wskazowke, co zrobic', () => {
    expect(wskazowkaProblemu('brak_stawki')).toContain('aneks');
    expect(wskazowkaProblemu('brak_daty')).toContain('daty sprzedaży');
    expect(wskazowkaProblemu('kilka_stawek')).toContain('nakładają');
  });
});
