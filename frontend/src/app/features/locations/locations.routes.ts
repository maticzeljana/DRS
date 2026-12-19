import { Routes } from '@angular/router';

import { roleGuard } from '../../core/guards/auth.guard';

export const LOCATIONS_ROUTES: Routes = [
  {
    path: '',
    loadComponent: () => import('./location-list/location-list').then((m) => m.LocationList),
  },
  {
    path: 'new',
    canActivate: [roleGuard('author')],
    loadComponent: () => import('./location-form/location-form').then((m) => m.LocationForm),
  },
  {
    path: ':id/edit',
    canActivate: [roleGuard('author')],
    loadComponent: () => import('./location-form/location-form').then((m) => m.LocationForm),
  },
  {
    path: ':id',
    loadComponent: () =>
      import('./location-detail/location-detail').then((m) => m.LocationDetail),
  },
];