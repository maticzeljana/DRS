import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';
import { SKIP_UNAUTHORIZED_HANDLING } from './http-context';

const api = new URL(environment.apiUrl);

/** true samo za zahteve ka našem API-ju (isti origin i putanja počinje sa /api). */
function isApiRequest(url: string): boolean {
  const target = new URL(url, window.location.origin);
  return (
    target.origin === api.origin &&
    (target.pathname === api.pathname || target.pathname.startsWith(api.pathname + '/'))
  );
}

/** Prijava i registracija vraćaju 401/400 zbog pogrešnih podataka, ne zbog isteka sesije. */
function isCredentialsEndpoint(url: string): boolean {
  const path = new URL(url, window.location.origin).pathname;
  return path.endsWith('/auth/login') || path.endsWith('/auth/register');
}

/**
 * Dodaje JWT u zahteve ka našem API-ju (nikad ka drugim adresama). Kad server odbije
 * token sa 401, briše sesiju i vodi korisnika na prijavu.
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const toApi = isApiRequest(req.url);
  const token = auth.token();
  const outgoing = toApi && token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;

  return next(outgoing).pipe(
    catchError((err: unknown) => {
      const sessionRejected =
        err instanceof HttpErrorResponse &&
        err.status === 401 &&
        toApi &&
        !!token &&
        !isCredentialsEndpoint(req.url) &&
        !req.context.get(SKIP_UNAUTHORIZED_HANDLING);

      if (sessionRejected) {
        auth.clearSession();
        if (!router.url.startsWith('/auth')) {
          void router.navigate(['/auth/login'], {
            queryParams: { returnUrl: router.url, reason: 'expired' },
          });
        }
      }
      return throwError(() => err);
    }),
  );
};
