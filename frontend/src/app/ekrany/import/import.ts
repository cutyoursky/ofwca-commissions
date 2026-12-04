import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';
import { RouterLink } from '@angular/router';
import { ApiService, komunikatBledu } from '../../api/api';
import { Id, ImportBatch, Towarzystwo } from '../../api/models';
import { KwotaPipe } from '../../wspolne/format';

@Component({
  selector: 'app-ekran-import',
  imports: [
    MatButtonModule,
    MatFormFieldModule,
    MatIconModule,
    MatSelectModule,
    MatSnackBarModule,
    MatTableModule,
    RouterLink,
    KwotaPipe,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './import.html',
  styleUrl: './import.scss',
})
export class EkranImport {
  private readonly api = inject(ApiService);
  private readonly snackBar = inject(MatSnackBar);

  protected readonly towarzystwa = signal<Towarzystwo[]>([]);
  protected readonly importy = signal<ImportBatch[]>([]);
  protected readonly wybraneTu = signal<Id | null>(null);
  protected readonly plik = signal<File | null>(null);
  protected readonly blad = signal<string | null>(null);
  protected readonly trwa = signal(false);

  protected readonly nazwaTu = computed(
    () => new Map(this.towarzystwa().map((t) => [t.id, t.nazwa])),
  );
  protected readonly kolumny = [
    'okres',
    'towarzystwo',
    'liczba',
    'podstawa',
    'prowizjaTu',
    'kontrolna',
    'akcje',
  ];

  constructor() {
    this.api.towarzystwa().subscribe({
      next: (lista) => {
        this.towarzystwa.set(lista);
        if (lista.length === 1) {
          this.wybraneTu.set(lista[0].id);
        }
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
    this.odswiez();
  }

  protected wybierzPlik(zdarzenie: Event): void {
    const input = zdarzenie.target as HTMLInputElement;
    this.plik.set(input.files?.[0] ?? null);
  }

  protected importuj(): void {
    const plik = this.plik();
    const tu = this.wybraneTu();
    if (!plik || tu === null) {
      return;
    }
    this.blad.set(null);
    this.trwa.set(true);
    this.api.importuj(plik, tu).subscribe({
      next: (batch) => {
        this.trwa.set(false);
        this.plik.set(null);
        this.snackBar.open(
          `Zaimportowano ${batch.liczbaTransakcji} transakcji za ${batch.okres}`,
          'OK',
          { duration: 5000 },
        );
        this.odswiez();
      },
      error: (e) => {
        this.trwa.set(false);
        this.blad.set(komunikatBledu(e));
      },
    });
  }

  protected usun(batch: ImportBatch): void {
    const tu = this.nazwaTu().get(batch.towarzystwoId) ?? '';
    const pytanie =
      `Usunąć import ${tu} za ${batch.okres} (${batch.liczbaTransakcji} transakcji)?\n` +
      'Rozliczenie tego miesiąca zostanie przeliczone bez niego.';
    if (!window.confirm(pytanie)) {
      return;
    }
    this.blad.set(null);
    this.api.usunImport(batch.id).subscribe({
      next: () => {
        this.snackBar.open(`Usunięto import za ${batch.okres}`, 'OK', { duration: 5000 });
        this.odswiez();
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }

  private odswiez(): void {
    this.api.importy().subscribe({
      next: (lista) => this.importy.set(lista),
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }
}
