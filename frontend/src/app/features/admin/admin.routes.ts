import { inject } from '@angular/core';
import { CanActivateFn, Router, Routes } from '@angular/router';
import { map } from 'rxjs';

import { AuthService } from '../../core/auth.service';


const adminGuard: CanActivateFn = (_, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  return auth.refreshUser().pipe(
    map(user => {
      if (!user && !auth.isLoggedIn()) {
        return router.createUrlTree(['/auth/login'], {
          queryParams: { returnUrl: state.url },
        });
      }

      return user?.role === 'admin' ||
        router.createUrlTree(['/forbidden']);
    }),
  );
};

export const ADMIN_ROUTES: Routes = [
  {
    path: 'role-requests',
    canActivate: [adminGuard],
    loadComponent: () =>
      import('./role-requests/admin-role-requests')
        .then(m => m.AdminRoleRequests),
  },
  {
    path: 'statistics',
    canActivate: [adminGuard],
    loadComponent: () => import('./statistics/admin-statistics').then(m => m.AdminStatistics),
  },
  {
    path: 'report',
    canActivate: [adminGuard],
    loadComponent: () => import('./report/admin-report').then(m => m.AdminReport),
  },
  {
    path: 'users',
    canActivate: [adminGuard],
    loadComponent: () => import('./users/admin-users').then(m => m.AdminUsers),
  },
];