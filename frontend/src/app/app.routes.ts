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
    path: 'rozliczenie',
    title: 'Rozliczenie',
    loadComponent: () =>
      import('./ekrany/rozliczenie/rozliczenie').then((m) => m.EkranRozliczenie),
  },
  {
    path: 'stawki',
    title: 'Stawki',
    loadComponent: () => import('./ekrany/stawki/stawki').then((m) => m.EkranStawki),
  },
  { path: '**', redirectTo: 'import' },
];
