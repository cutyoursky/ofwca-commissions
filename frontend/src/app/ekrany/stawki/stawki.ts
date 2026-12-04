import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
  input,
  signal,
} from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatTableModule } from '@angular/material/table';
import { forkJoin } from 'rxjs';
import { ApiService, komunikatBledu } from '../../api/api';
import { Id, Ofwca, Produkt, Stawka } from '../../api/models';
import { formatujProcent } from '../../wspolne/format';
import { DaneFormularza, FormularzStawki } from './formularz-stawki';

type Filtr = { ofwcaId?: Id; produktId?: Id };

/** Stawki z aneksow: podglad z filtrem, dodawanie, zmiana i usuwanie. */
@Component({
  selector: 'app-ekran-stawki',
  imports: [MatButtonModule, MatFormFieldModule, MatIconModule, MatSelectModule, MatTableModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './stawki.html',
  styleUrl: './stawki.scss',
})
export class EkranStawki implements OnInit {
  private readonly api = inject(ApiService);
  private readonly okno = inject(MatDialog);

  /** ?ofwcaId=&produktId= z adresu (np. z ekranu Do wyjasnienia) – filtr startowy */
  readonly ofwcaId = input<string>();
  readonly produktId = input<string>();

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

  protected readonly kolumny = [
    'ofwca',
    'tu',
    'produkt',
    'typ',
    'ac',
    'procent',
    'od',
    'do',
    'aneks',
    'akcje',
  ];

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
  }

  ngOnInit(): void {
    const filtr: Filtr = {};
    if (this.ofwcaId()) {
      filtr.ofwcaId = Number(this.ofwcaId());
    }
    if (this.produktId()) {
      filtr.produktId = Number(this.produktId());
    }
    this.filtr.set(filtr);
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

  protected dodaj(): void {
    this.otworzFormularz({});
  }

  protected zmien(id: Id): void {
    this.otworzFormularz({ stawka: this.stawki().find((s) => s.id === id) });
  }

  protected usun(id: Id): void {
    const wiersz = this.wiersze().find((w) => w.id === id);
    const opis = wiersz ? `${wiersz.ofwca}, ${wiersz.produkt}, ${wiersz.procent} (${wiersz.aneks})` : '';
    if (!window.confirm(`Usunąć stawkę: ${opis}?`)) {
      return;
    }
    this.blad.set(null);
    this.api.usunStawke(id).subscribe({
      next: () => this.pobierz(),
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }

  private otworzFormularz(dane: Partial<DaneFormularza>): void {
    const pelne: DaneFormularza = {
      osoby: this.osobyDoFiltra(),
      produkty: this.produkty(),
      nazwyTu: this.nazwyTu(),
      ...dane,
    };
    this.okno
      .open(FormularzStawki, { data: pelne, width: '640px' })
      .afterClosed()
      .subscribe((zapisana) => {
        if (zapisana) {
          this.pobierz();
        }
      });
  }

  private pobierz(): void {
    this.api.stawki(this.filtr()).subscribe({
      next: (lista) => this.stawki.set(lista),
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }
}
