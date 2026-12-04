import { ChangeDetectionStrategy, Component } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatToolbarModule } from '@angular/material/toolbar';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, MatToolbarModule, MatButtonModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  protected readonly ekrany = [
    { sciezka: '/import', nazwa: 'Import' },
    { sciezka: '/do-wyjasnienia', nazwa: 'Do wyjaśnienia' },
    { sciezka: '/rozliczenie', nazwa: 'Rozliczenie' },
    { sciezka: '/stawki', nazwa: 'Stawki' },
  ];
}
