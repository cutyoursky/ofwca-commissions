import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { ApiService, komunikatBledu } from '../../api/api';
import { Id, Ofwca, Produkt, Stawka, StawkaZapis, TypPolisy } from '../../api/models';

export interface DaneFormularza {
  osoby: Ofwca[]; // tylko rodzaj = 'ofwca'
  produkty: Produkt[];
  nazwyTu: Map<Id, string>;
  stawka?: Stawka; // edycja; brak = nowa stawka
  wstepne?: Partial<StawkaZapis>; // np. z ekranu Do wyjasnienia
}

/** Okno dodawania / zmiany stawki. Zamyka sie zapisana Stawka; blad API zostaje w oknie. */
@Component({
  selector: 'app-formularz-stawki',
  imports: [
    ReactiveFormsModule,
    MatButtonModule,
    MatDialogModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './formularz-stawki.html',
  styleUrl: './formularz-stawki.scss',
})
export class FormularzStawki {
  private readonly api = inject(ApiService);
  private readonly okno = inject<MatDialogRef<FormularzStawki, Stawka>>(MatDialogRef);
  protected readonly dane = inject<DaneFormularza>(MAT_DIALOG_DATA);

  protected readonly blad = signal<string | null>(null);
  protected readonly zapisywanie = signal(false);
  protected readonly tytul = this.dane.stawka ? 'Zmiana stawki' : 'Nowa stawka';

  private readonly start: Partial<StawkaZapis> = this.dane.stawka ?? this.dane.wstepne ?? {};

  protected readonly formularz = inject(FormBuilder).group({
    ofwcaId: [this.start.ofwcaId ?? (null as Id | null), Validators.required],
    produktId: [this.start.produktId ?? (null as Id | null), Validators.required],
    typPolisy: [this.start.typPolisy ?? (null as TypPolisy | null)],
    czyAc: [this.start.czyAc ?? (null as boolean | null)],
    procent: [
      this.start.procent ?? (null as number | null),
      [Validators.required, Validators.min(0.01), Validators.max(100)],
    ],
    dataOd: [this.start.dataOd ?? '', Validators.required],
    dataDo: [this.start.dataDo ?? ''],
    aneksRef: [this.start.aneksRef ?? '', Validators.required],
  });

  protected nazwaProduktu(p: Produkt): string {
    const tu = this.dane.nazwyTu.get(p.towarzystwoId);
    return tu ? `${p.kodProduktu} (${tu})` : p.kodProduktu;
  }

  protected zapisz(): void {
    if (this.formularz.invalid) {
      this.formularz.markAllAsTouched();
      return;
    }
    const v = this.formularz.getRawValue();
    const zapis: StawkaZapis = {
      ofwcaId: v.ofwcaId!,
      produktId: v.produktId!,
      typPolisy: v.typPolisy,
      czyAc: v.czyAc,
      procent: Number(v.procent),
      dataOd: v.dataOd!,
      dataDo: v.dataDo ? v.dataDo : null,
      aneksRef: v.aneksRef!.trim(),
    };
    const stawka = this.dane.stawka;
    const wywolanie = stawka
      ? this.api.zmienStawke(stawka.id, zapis)
      : this.api.dodajStawke(zapis);

    this.blad.set(null);
    this.zapisywanie.set(true);
    wywolanie.subscribe({
      next: (zapisana) => this.okno.close(zapisana),
      error: (e) => {
        this.zapisywanie.set(false);
        this.blad.set(komunikatBledu(e));
      },
    });
  }
}
