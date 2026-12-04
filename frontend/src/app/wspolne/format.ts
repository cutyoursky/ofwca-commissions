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

const LICZBA = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 2 });

/** Stawka.procent: 9 -> '9%', 12.5 -> '12,5%' */
export function formatujProcent(procent: number): string {
  return `${LICZBA.format(procent)}%`;
}

const MIESIAC_ROK = new Intl.DateTimeFormat('pl-PL', { month: 'long', year: 'numeric' });

/** Okres 'YYYY-MM' -> 'sierpień 2026' */
export function formatujOkres(okres: string): string {
  const [rok, miesiac] = okres.split('-').map(Number);
  return MIESIAC_ROK.format(new Date(rok, miesiac - 1, 1));
}
