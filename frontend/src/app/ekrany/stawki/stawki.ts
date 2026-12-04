import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatTableModule } from '@angular/material/table';
import { forkJoin } from 'rxjs';
import { ApiService, komunikatBledu } from '../../api/api';
import { Id, Ofwca, Produkt, Stawka } from '../../api/models';
import { formatujProcent } from '../../wspolne/format';

type Filtr = { ofwcaId?: Id; produktId?: Id };

/** Podglad stawek z aneksow (API nie ma edycji stawek). */
@Component({
  selector: 'app-ekran-stawki',
  imports: [MatFormFieldModule, MatSelectModule, MatTableModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './stawki.html',
  styleUrl: './stawki.scss',
})
export class EkranStawki {
  private readonly api = inject(ApiService);

  protected readonly stawki = signal<Stawka[]>([]);
  protected readonly osoby = signal<Ofwca[]>([]);
  protected readonly produkty = signal<Produkt[]>([]);
  protected readonly nazwyTu = signal(new Map<Id, string>());
  protected readonly filtr = signal<Filtr>({});
  protected readonly blad = signal<string | null>(null);

  protected readonly osobyDoFiltra = computed(() =>
    this.osoby().filter((o) => o.rodzaj === 'ofwca'),
  );
  private readonly nazwaOsoby = computed(
    () => new Map(this.osoby().map((o) => [o.id, o.imieNazwisko])),
  );
  private readonly produktPoId = computed(() => new Map(this.produkty().map((p) => [p.id, p])));

  protected readonly wiersze = computed(() =>
    this.stawki().map((s) => {
      const produkt = this.produktPoId().get(s.produktId);
      return {
        id: s.id,
        ofwca: this.nazwaOsoby().get(s.ofwcaId) ?? '',
        tu: produkt ? (this.nazwyTu().get(produkt.towarzystwoId) ?? '') : '',
        produkt: produkt?.kodProduktu ?? '',
        typ: s.typPolisy ?? 'dowolny',
        ac: s.czyAc === null ? 'dowolne' : s.czyAc ? 'z AC' : 'bez AC',
        procent: formatujProcent(s.procent),
        od: s.dataOd,
        do: s.dataDo ?? 'obowiązuje',
        aneks: s.aneksRef,
      };
    }),
  );

  protected readonly kolumny = ['ofwca', 'tu', 'produkt', 'typ', 'ac', 'procent', 'od', 'do', 'aneks'];

  constructor() {
    forkJoin({
      osoby: this.api.ofwca(),
      produkty: this.api.produkty(),
      towarzystwa: this.api.towarzystwa(),
    }).subscribe({
      next: ({ osoby, produkty, towarzystwa }) => {
        this.osoby.set(osoby);
        this.produkty.set(produkty);
        this.nazwyTu.set(new Map(towarzystwa.map((t) => [t.id, t.nazwa])));
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
    this.pobierz();
  }

  protected ustawFiltr(zmiana: Filtr): void {
    const nowy: Filtr = { ...this.filtr(), ...zmiana };
    for (const klucz of Object.keys(nowy) as (keyof Filtr)[]) {
      if (nowy[klucz] === undefined) {
        delete nowy[klucz];
      }
    }
    this.filtr.set(nowy);
    this.pobierz();
  }

  private pobierz(): void {
    this.api.stawki(this.filtr()).subscribe({
      next: (lista) => this.stawki.set(lista),
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }
}
