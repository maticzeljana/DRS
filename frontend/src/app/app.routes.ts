import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: 'catches',
    loadChildren: () => import('./features/catches/catches.routes').then((m) => m.CATCHES_ROUTES),
  },
];
