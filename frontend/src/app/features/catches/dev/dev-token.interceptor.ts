import { HttpInterceptorFn } from '@angular/common/http';

// STUB(Željana): privremeni interceptor dok Željanin core (AuthService + interceptor)
// ne bude spojen. Čita JWT iz localStorage['token'] i dodaje ga u zahtev.
// Kada Željana spoji svoj interceptor, obrisati ovaj fajl i liniju u app.config.ts.
export const devTokenInterceptor: HttpInterceptorFn = (req, next) => {
  const token = localStorage.getItem('token');
  return next(token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req);
};
