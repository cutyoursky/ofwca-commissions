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
import { RouterLink } from '@angular/router';
import { ApiService, komunikatBledu } from '../../api/api';
import { Okres, PodsumowanieMiesiaca, Rozliczenie } from '../../api/models';
import { KwotaPipe, formatujOkres } from '../../wspolne/format';

/** Nota prowizyjna jednej OFWCA za okres – widok do druku (przegladarka: Zapisz jako PDF). */
@Component({
  selector: 'app-ekran-nota',
  imports: [MatButtonModule, MatIconModule, RouterLink, KwotaPipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './nota.html',
  styleUrl: './nota.scss',
})
export class EkranNota implements OnInit {
  private readonly api = inject(ApiService);

  /** z trasy /rozliczenie/:okres/nota/:ofwcaId */
  readonly okres = input.required<Okres>();
  readonly ofwcaId = input.required<string>();

  protected readonly rozliczenie = signal<Rozliczenie | null>(null);
  protected readonly podsumowanie = signal<PodsumowanieMiesiaca | null>(null);
  protected readonly blad = signal<string | null>(null);
  protected readonly okresSlownie = computed(() => formatujOkres(this.okres()));
  protected readonly dataWystawienia = new Date().toLocaleDateString('pl-PL');

  ngOnInit(): void {
    const id = Number(this.ofwcaId());
    this.api.podsumowanie(this.okres()).subscribe({
      next: (p) => {
        this.podsumowanie.set(p);
        const nota = p.rozliczenia.find((r) => r.ofwcaId === id) ?? null;
        this.rozliczenie.set(nota);
        if (!nota) {
          this.blad.set(`Brak noty dla tej osoby w okresie ${this.okres()}`);
        }
      },
      error: (e) => this.blad.set(komunikatBledu(e)),
    });
  }

  protected drukuj(): void {
    window.print();
  }
}
