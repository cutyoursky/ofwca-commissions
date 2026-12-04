import { HttpErrorResponse } from '@angular/common/http';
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
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatTableModule } from '@angular/material/table';
import { RouterLink } from '@angular/router';
import { ApiService, komunikatBledu } from '../../api/api';
import { Okres, PodsumowanieMiesiaca } from '../../api/models';
import { KwotaPipe } from '../../wspolne/format';

@Component({
  selector: 'app-ekran-rozliczenie',
  imports: [
    MatButtonModule,
    MatCardModule,
    MatFormFieldModule,
    MatSelectModule,
    MatTableModule,
    RouterLink,
    KwotaPipe,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './rozliczenie.html',
  styleUrl: './rozliczenie.scss',
})
export class EkranRozliczenie implements OnInit {
  private readonly api = inject(ApiService);

  /** ?okres=YYYY-MM z adresu (powrot z noty); bez niego najnowszy okres z importow */
  readonly okres = input<Okres>();

  protected readonly okresy = signal<Okres[]>([]);
  protected readonly wybranyOkres = signal<Okres | null>(null);
  protected readonly podsumowanie = signal<PodsumowanieMiesiaca | null>(null);
  protected readonly blad = signal<string | null>(null);
  /** 422 z podsumowania = transakcja bez prowizji (brak stawki / daty / kilka stawek) */
  protected readonly brakStawki = signal(false);
  protected readonly zaladowano = signal(false);

  protected readonly kolumny = ['ofwca', 'liczba', 'podstawa', 'kwota', 'nota'];
  protected readonly sumaPodstawy = computed(
    () => this.podsumowanie()?.rozliczenia.reduce((s, r) => s + r.sumaPodstawy, 0) ?? 0,
  );

  ngOnInit(): void {
    this.api.importy().subscribe({
      next: (importy) => {
        // API zwraca najnowszy okres pierwszy; Set zachowuje kolejnosc
        const okresy = [...new Set(importy.map((b) => b.okres))];
        this.okresy.set(okresy);
        this.zaladowano.set(true);
        const startowy = this.okres() ?? okresy[0];
        if (startowy) {
          this.wybierzOkres(startowy);
        }
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }

  protected zatwierdz(): void {
    const okres = this.wybranyOkres();
    if (
      !okres ||
      !window.confirm(
        `Zatwierdzić rozliczenie za ${okres}?
` +
          'Kwoty zostaną zamrożone; importów za ten miesiąc nie będzie można dodać ani usunąć.',
      )
    ) {
      return;
    }
    this.blad.set(null);
    this.brakStawki.set(false);
    this.api.zatwierdz(okres).subscribe({
      next: (p) => this.podsumowanie.set(p),
      error: (e) => this.pokazBlad(e),
    });
  }

  protected cofnij(): void {
    const okres = this.wybranyOkres();
    if (
      !okres ||
      !window.confirm(
        `Cofnąć zatwierdzenie rozliczenia za ${okres}?
` +
          'Kwoty znów będą liczone na bieżąco ze stawek i mogą się zmienić.',
      )
    ) {
      return;
    }
    this.blad.set(null);
    this.api.cofnijZatwierdzenie(okres).subscribe({
      next: () => this.wybierzOkres(okres),
      error: (e) => this.pokazBlad(e),
    });
  }

  private pokazBlad(e: unknown): void {
    this.blad.set(komunikatBledu(e));
    this.brakStawki.set(e instanceof HttpErrorResponse && e.status === 422);
  }

  protected wybierzOkres(okres: Okres): void {
    this.wybranyOkres.set(okres);
    this.podsumowanie.set(null);
    this.blad.set(null);
    this.brakStawki.set(false);
    this.api.podsumowanie(okres).subscribe({
      next: (p) => this.podsumowanie.set(p),
      error: (e) => this.pokazBlad(e),
    });
  }
}
