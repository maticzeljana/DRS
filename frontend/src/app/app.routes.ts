import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: 'auth',
    loadChildren: () => import('./features/auth/auth.routes').then((m) => m.AUTH_ROUTES),
  },
  {
    path: 'catches',
    loadChildren: () => import('./features/catches/catches.routes').then((m) => m.CATCHES_ROUTES),
  },
  // Privremeno, dok layout ne dobije početnu stranicu.
  { path: '', pathMatch: 'full', redirectTo: 'auth/register' },
];
