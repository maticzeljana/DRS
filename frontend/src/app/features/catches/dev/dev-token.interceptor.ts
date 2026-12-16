import { HttpInterceptorFn } from '@angular/common/http';

import { environment } from '../../../../environments/environment';

// STUB(Željana): privremeni interceptor dok Željanin core (AuthService + interceptor)
// ne bude spojen. Čita JWT iz localStorage['token'] i dodaje ga u zahtev.
// Kada Željana spoji svoj interceptor, obrisati ovaj fajl i liniju u app.config.ts.

const api = new URL(environment.apiUrl);

/** true samo za zahteve ka našem API-ju (isti origin i putanja počinje sa /api). */
function isApiRequest(url: string): boolean {
  const target = new URL(url, window.location.origin);
  return target.origin === api.origin && (target.pathname === api.pathname || target.pathname.startsWith(api.pathname + '/'));
}

export const devTokenInterceptor: HttpInterceptorFn = (req, next) => {
  const token = localStorage.getItem('token');
  // Token nikad ne šaljemo na adrese van našeg API-ja
  if (!token || !isApiRequest(req.url)) return next(req);
  return next(req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }));
};
