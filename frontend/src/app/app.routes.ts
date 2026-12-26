import { Routes } from '@angular/router';
import { authGuard, guestGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  {
    path: 'auth',
    canActivate: [guestGuard],
    loadChildren: () =>
      import('./features/auth/auth.routes').then((m) => m.AUTH_ROUTES),
  },

  {
    path: '',
    canActivate: [authGuard],
    canActivateChild: [authGuard],
    loadComponent: () =>
      import('./core/layout/layout').then((m) => m.Layout),
    children: [
      {
        path: '',
        pathMatch: 'full',
        redirectTo: 'locations',
      },
      {
        path: 'catches',
        loadChildren: () =>
          import('./features/catches/catches.routes').then(
            (m) => m.CATCHES_ROUTES,
          ),
      },
      {
        path: 'locations',
        loadChildren: () =>
          import('./features/locations/locations.routes').then(
            (m) => m.LOCATIONS_ROUTES,
          ),
      },
      {
        path: 'popular',
        loadComponent: () =>
          import('./features/rankings/rankings-page/rankings-page').then(
            (m) => m.RankingsPage,
          ),
      },
      {
        path: 'authors/:id',
        loadComponent: () =>
          import('./features/authors/author-profile/author-profile').then(
            (m) => m.AuthorProfile,
          ),
      },
      {
        path: 'role-requests',
        loadComponent: () =>
          import(
            './features/role-requests/role-request-page/role-request-page'
          ).then((m) => m.RoleRequestPage),
      },
      {
        path: 'admin',
        loadChildren: () => import('./features/admin/admin.routes').then(m => m.ADMIN_ROUTES),
      },
      {
        path: 'profile',
        loadChildren: () => import('./features/profile/profile.routes').then((m) => m.PROFILE_ROUTES),
      },
      {
        path: 'forbidden',
        loadComponent: () =>
          import('./core/pages/forbidden').then((m) => m.Forbidden),
      },
      {
        path: '**',
        loadComponent: () =>
          import('./core/pages/not-found').then((m) => m.NotFound),
      },
    ],
  },
];