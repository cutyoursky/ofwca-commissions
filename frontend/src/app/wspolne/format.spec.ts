import { KwotaPipe, formatujKwote } from './format';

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
