import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';
import { ApiService, komunikatBledu } from '../../api/api';
import { Id, ImportBatch, Ofwca, Produkt, Transakcja } from '../../api/models';
import { KwotaPipe, opisProblemu, wskazowkaProblemu } from '../../wspolne/format';
import { FormularzStawki } from '../stawki/formularz-stawki';

/** '1 transakcja', '3 transakcje', '5 transakcji' */
export function licznikTransakcji(n: number): string {
  if (n === 1) {
    return '1 transakcja';
  }
  const jednosci = n % 10;
  const dziesiatki = n % 100;
  const forma =
    jednosci >= 2 && jednosci <= 4 && (dziesiatki < 12 || dziesiatki > 14)
      ? 'transakcje'
      : 'transakcji';
  return `${n} ${forma}`;
}

/** Transakcje OFWCA, dla ktorych program nie wyliczyl prowizji (nie zgaduje stawki). */
@Component({
  selector: 'app-ekran-do-wyjasnienia',
  imports: [MatButtonModule, MatIconModule, MatTableModule, RouterLink, KwotaPipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './do-wyjasnienia.html',
})
export class EkranDoWyjasnienia {
  private readonly api = inject(ApiService);
  private readonly okno = inject(MatDialog);

  protected readonly transakcje = signal<Transakcja[]>([]);
  protected readonly importy = signal(new Map<Id, ImportBatch>());
  protected readonly nazwyTu = signal(new Map<Id, string>());
  private readonly listaProduktow = signal<Produkt[]>([]);
  private readonly listaOsob = signal<Ofwca[]>([]);
  protected readonly produkty = computed(
    () => new Map(this.listaProduktow().map((p) => [p.id, p.kodProduktu])),
  );
  protected readonly osoby = computed(
    () => new Map(this.listaOsob().map((o) => [o.id, o.imieNazwisko])),
  );
  protected readonly blad = signal<string | null>(null);
  protected readonly zaladowano = signal(false);

  protected readonly licznik = computed(
    () => `${licznikTransakcji(this.transakcje().length)} bez prowizji`,
  );
  protected readonly opisProblemu = opisProblemu;
  protected readonly wskazowkaProblemu = wskazowkaProblemu;

  protected readonly kolumny = [
    'okres',
    'tu',
    'nrPolisy',
    'produkt',
    'ofwca',
    'data',
    'podstawa',
    'problem',
    'akcje',
  ];

  constructor() {
    this.pobierz();
  }

  /** Brak stawki: formularz nowej stawki z osoba, produktem i data sprzedazy transakcji. */
  protected dodajStawke(t: Transakcja): void {
    this.okno
      .open(FormularzStawki, {
        width: '640px',
        data: {
          osoby: this.listaOsob().filter((o) => o.rodzaj === 'ofwca'),
          produkty: this.listaProduktow(),
          nazwyTu: this.nazwyTu(),
          wstepne: {
            ofwcaId: t.ofwcaId,
            produktId: t.produktId,
            dataOd: t.dataSprzedazy ?? '',
          },
        },
      })
      .afterClosed()
      .subscribe((zapisana) => {
        if (zapisana) {
          this.pobierz();
        }
      });
  }

  private pobierz(): void {
    forkJoin({
      transakcje: this.api.doWyjasnienia(),
      importy: this.api.importy(),
      towarzystwa: this.api.towarzystwa(),
      produkty: this.api.produkty(),
      osoby: this.api.ofwca(),
    }).subscribe({
      next: ({ transakcje, importy, towarzystwa, produkty, osoby }) => {
        this.transakcje.set(transakcje);
        this.importy.set(new Map(importy.map((b) => [b.id, b])));
        this.nazwyTu.set(new Map(towarzystwa.map((t) => [t.id, t.nazwa])));
        this.listaProduktow.set(produkty);
        this.listaOsob.set(osoby);
        this.zaladowano.set(true);
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }

  protected okres(t: Transakcja): string {
    return this.importy().get(t.batchId)?.okres ?? '';
  }

  protected tu(t: Transakcja): string {
    const batch = this.importy().get(t.batchId);
    return batch ? (this.nazwyTu().get(batch.towarzystwoId) ?? '') : '';
  }
}
