import { inject } from '@angular/core';
import { Router, Routes } from '@angular/router';

import { AuthService } from './core/auth.service';

export const routes: Routes = [
  {
    path: 'auth',
    loadChildren: () => import('./features/auth/auth.routes').then((m) => m.AUTH_ROUTES),
  },
  {
    path: 'catches',
    loadChildren: () => import('./features/catches/catches.routes').then((m) => m.CATCHES_ROUTES),
  },
  {
    path: 'locations',
    loadChildren: () =>
      import('./features/locations/locations.routes').then((m) => m.LOCATIONS_ROUTES),
  },
  {
    path: 'role-requests',
    canActivate: [
      () =>
        inject(AuthService).isLoggedIn() ||
        inject(Router).createUrlTree(['/auth/login'], {
          queryParams: { returnUrl: '/role-requests' },
        }),
    ],
    loadComponent: () =>
      import(
        './features/role-requests/role-request-page/role-request-page'
      ).then((m) => m.RoleRequestPage),
  },
  {
    path: 'admin/role-requests',
    canActivate: [
      () => {
        const auth = inject(AuthService);
        const router = inject(Router);

        if (!auth.isLoggedIn()) {
          return router.createUrlTree(['/auth/login'], {
            queryParams: { returnUrl: '/admin/role-requests' },
          });
        }

        return auth.hasRole('admin')
          ? true
          : router.createUrlTree(['/locations']);
      },
    ],
    loadComponent: () =>
      import(
        './features/admin/role-requests/admin-role-requests'
      ).then((m) => m.AdminRoleRequests),
  },

  // Privremeno, dok layout ne dobije početnu stranicu.
  { path: '', pathMatch: 'full', redirectTo: 'auth/login' },
];
