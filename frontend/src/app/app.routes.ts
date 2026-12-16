import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: 'auth',
    loadChildren: () => import('./features/auth/auth.routes').then((m) => m.AUTH_ROUTES),
  },
  // Privremeno, dok layout ne dobije početnu stranicu.
  { path: '', pathMatch: 'full', redirectTo: 'auth/register' },
];
