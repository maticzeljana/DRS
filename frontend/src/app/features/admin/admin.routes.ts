import { inject } from '@angular/core';
import { Router, Routes } from '@angular/router';
import { AuthService } from '../../core/auth.service';

export const ADMIN_ROUTES: Routes = [
  {
    path: 'users',
    canActivate: [
      () => inject(AuthService).hasRole('admin') ||
        inject(Router).createUrlTree(['/forbidden']),
    ],
    loadComponent: () => import('./users/admin-users').then(m => m.AdminUsers),
  },
];