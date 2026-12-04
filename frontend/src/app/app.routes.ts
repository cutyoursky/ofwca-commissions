import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'import' },
  {
    path: 'import',
    title: 'Import',
    loadComponent: () => import('./ekrany/import/import').then((m) => m.EkranImport),
  },
  {
    path: 'import/:id/transakcje',
    title: 'Transakcje importu',
    loadComponent: () =>
      import('./ekrany/transakcje/transakcje').then((m) => m.EkranTransakcje),
  },
  {
    path: 'do-wyjasnienia',
    title: 'Do wyjaśnienia',
    loadComponent: () =>
      import('./ekrany/do-wyjasnienia/do-wyjasnienia').then((m) => m.EkranDoWyjasnienia),
  },
  {
    path: 'rozliczenie',
    title: 'Rozliczenie',
    loadComponent: () =>
      import('./ekrany/rozliczenie/rozliczenie').then((m) => m.EkranRozliczenie),
  },
  {
    path: 'rozliczenie/:okres/nota/:ofwcaId',
    title: 'Nota prowizyjna',
    loadComponent: () => import('./ekrany/nota/nota').then((m) => m.EkranNota),
  },
  {
    path: 'stawki',
    title: 'Stawki',
    loadComponent: () => import('./ekrany/stawki/stawki').then((m) => m.EkranStawki),
  },
  { path: '**', redirectTo: 'import' },
];
