import { Pipe, PipeTransform } from '@angular/core';
import { Kwota } from '../api/models';

const ZLOTE = new Intl.NumberFormat('pl-PL', {
  style: 'currency',
  currency: 'PLN',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  useGrouping: true,
});

/** 1234.5 -> '1 234,50 zł'; null -> '–'. Backend liczy w Decimal, tu tylko wyswietlamy. */
export function formatujKwote(kwota: Kwota | null | undefined): string {
  return kwota === null || kwota === undefined ? '–' : ZLOTE.format(kwota);
}

@Pipe({ name: 'kwota' })
export class KwotaPipe implements PipeTransform {
  transform(kwota: Kwota | null | undefined): string {
    return formatujKwote(kwota);
  }
}
