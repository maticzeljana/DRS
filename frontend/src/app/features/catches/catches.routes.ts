import { Routes } from '@angular/router';

export const CATCHES_ROUTES: Routes = [
  { path: 'mine', loadComponent: () => import('./my-catches/my-catches').then((m) => m.MyCatches) },
  { path: 'new/:locationId', loadComponent: () => import('./catch-form/catch-form').then((m) => m.CatchForm) },
  { path: ':id/edit', loadComponent: () => import('./catch-form/catch-form').then((m) => m.CatchForm) },
];
