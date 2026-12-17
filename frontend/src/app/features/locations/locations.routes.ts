import { Routes } from '@angular/router';

export const LOCATIONS_ROUTES: Routes = [
  {
    path: '',
    loadComponent: () => import('./location-list/location-list').then((m) => m.LocationList),
  },
  {
    path: ':id',
    loadComponent: () =>
      import('./location-detail/location-detail').then((m) => m.LocationDetail),
  },
];