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
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';
import { ApiService, komunikatBledu } from '../../api/api';
import { Okres, Transakcja } from '../../api/models';
import { KwotaPipe, opisProblemu } from '../../wspolne/format';

@Component({
  selector: 'app-ekran-transakcje',
  imports: [MatButtonModule, MatIconModule, MatTableModule, RouterLink, KwotaPipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './transakcje.html',
})
export class EkranTransakcje implements OnInit {
  private readonly api = inject(ApiService);

  /** :id z trasy /import/:id/transakcje (withComponentInputBinding) */
  readonly id = input.required<string>();

  protected readonly transakcje = signal<Transakcja[]>([]);
  protected readonly okres = signal<Okres | null>(null);
  protected readonly produkty = signal(new Map<number, string>());
  protected readonly osoby = signal(new Map<number, string>());
  protected readonly blad = signal<string | null>(null);

  protected readonly sumaPodstawy = computed(() =>
    this.transakcje().reduce((s, t) => s + t.podstawa, 0),
  );
  protected readonly sumaProwizjiTu = computed(() =>
    this.transakcje().reduce((s, t) => s + t.prowizjaTu, 0),
  );
  protected readonly sumaProwizjiOfwca = computed(() =>
    this.transakcje().reduce((s, t) => s + (t.prowizjaOfwca ?? 0), 0),
  );
  protected readonly liczbaProblemow = computed(
    () => this.transakcje().filter((t) => t.problemy.length > 0).length,
  );
  protected readonly opisProblemu = opisProblemu;

  protected readonly kolumny = [
    'nrPolisy',
    'produkt',
    'ofwca',
    'data',
    'typ',
    'ac',
    'korekta',
    'podstawa',
    'prowizjaTu',
    'prowizjaOfwca',
    'problem',
  ];

  ngOnInit(): void {
    const importId = Number(this.id());
    forkJoin({
      transakcje: this.api.transakcje(importId),
      produkty: this.api.produkty(),
      osoby: this.api.ofwca(),
      importy: this.api.importy(),
    }).subscribe({
      next: ({ transakcje, produkty, osoby, importy }) => {
        this.transakcje.set(transakcje);
        this.produkty.set(new Map(produkty.map((p) => [p.id, p.kodProduktu])));
        this.osoby.set(new Map(osoby.map((o) => [o.id, o.imieNazwisko])));
        this.okres.set(importy.find((b) => b.id === importId)?.okres ?? null);
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }
}
