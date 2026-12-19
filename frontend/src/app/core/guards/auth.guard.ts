import { inject } from '@angular/core';
import { CanActivateChildFn, CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';

import { AuthService } from '../auth.service';
import { UserRole } from '../models/user.model';

export const authGuard: CanActivateFn & CanActivateChildFn = (_route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.isLoggedIn()
    ? true
    : router.createUrlTree(['/auth/login'], { queryParams: { returnUrl: state.url } });
};

export const guestGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.isLoggedIn() ? router.createUrlTree(['/locations']) : true;
};

export function roleGuard(...roles: UserRole[]): CanActivateFn {
  return (_route, state) => {
    const auth = inject(AuthService);
    const router = inject(Router);
    const toLogin = () =>
      router.createUrlTree(['/auth/login'], { queryParams: { returnUrl: state.url } });

    if (!auth.isLoggedIn()) return toLogin();
    if (auth.hasRole(...roles)) return true;

    return auth.refreshUser().pipe(
      map(() => {
        if (!auth.isLoggedIn()) return toLogin();
        return auth.hasRole(...roles) ? true : router.createUrlTree(['/forbidden']);
      }),
    );
  };
}
