import { HttpClient, HttpContext, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { environment } from '../../environments/environment';
import { authInterceptor } from './auth.interceptor';
import { SKIP_UNAUTHORIZED_HANDLING } from './http-context';

const API = environment.apiUrl;
const UNAUTHORIZED = { status: 401, statusText: 'Unauthorized' };

describe('authInterceptor', () => {
  let client: HttpClient;
  let http: HttpTestingController;
  let navigate: jasmine.Spy;

  beforeEach(() => {
    localStorage.setItem('token', 'jwt-token');
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    client = TestBed.inject(HttpClient);
    http = TestBed.inject(HttpTestingController);
    navigate = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  it('dodaje Bearer token u zahteve ka našem API-ju', () => {
    client.get(`${API}/locations`).subscribe();
    const req = http.expectOne(`${API}/locations`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer jwt-token');
    req.flush([]);
  });

  it('ne dodaje zaglavlje kad nema tokena', () => {
    localStorage.removeItem('token');
    client.get(`${API}/locations`).subscribe();
    const req = http.expectOne(`${API}/locations`);
    expect(req.request.headers.has('Authorization')).toBeFalse();
    req.flush([]);
  });

  it('ne šalje token na tuđe adrese', () => {
    client.get('https://api.cloudinary.com/v1/upload').subscribe();
    const req = http.expectOne('https://api.cloudinary.com/v1/upload');
    expect(req.request.headers.has('Authorization')).toBeFalse();
    req.flush({});
  });

  it('ne šalje token na adresu koja samo liči na naš API', () => {
    const lookalike = `${new URL(API).origin}/apix/locations`;
    client.get(lookalike).subscribe();
    const req = http.expectOne(lookalike);
    expect(req.request.headers.has('Authorization')).toBeFalse();
    req.flush({});
  });

  it('401 sa našeg API-ja briše sesiju i vodi na prijavu', () => {
    client.get(`${API}/locations`).subscribe({ error: () => undefined });
    http.expectOne(`${API}/locations`).flush({ error: 'x' }, UNAUTHORIZED);

    expect(localStorage.getItem('token')).toBeNull();
    http.expectNone(`${API}/auth/logout`); 
    expect(navigate).toHaveBeenCalledWith(['/auth/login'], {
      queryParams: { returnUrl: '/', reason: 'expired' },
    });
  });

  it('greška se prosleđuje pozivaocu', () => {
    let status = 0;
    client.get(`${API}/locations`).subscribe({ error: (e) => (status = e.status) });
    http.expectOne(`${API}/locations`).flush({ error: 'x' }, UNAUTHORIZED);
    expect(status).toBe(401);
  });

  it('401 pri prijavi (pogrešna lozinka) ne briše sesiju', () => {
    client.post(`${API}/auth/login`, {}).subscribe({ error: () => undefined });
    http.expectOne(`${API}/auth/login`).flush({ error: 'x' }, UNAUTHORIZED);

    expect(localStorage.getItem('token')).toBe('jwt-token');
    expect(navigate).not.toHaveBeenCalled();
  });

  it('zahtev označen SKIP_UNAUTHORIZED_HANDLING ne pokreće odjavu', () => {
    const context = new HttpContext().set(SKIP_UNAUTHORIZED_HANDLING, true);
    client.get(`${API}/users/me`, { context }).subscribe({ error: () => undefined });
    http.expectOne(`${API}/users/me`).flush({ error: 'x' }, UNAUTHORIZED);

    expect(localStorage.getItem('token')).toBe('jwt-token');
    expect(navigate).not.toHaveBeenCalled();
  });

  it('ostale greške (500) ne pokreću odjavu', () => {
    client.get(`${API}/locations`).subscribe({ error: () => undefined });
    http.expectOne(`${API}/locations`).flush({ error: 'x' }, { status: 500, statusText: 'Server Error' });

    expect(localStorage.getItem('token')).toBe('jwt-token');
    expect(navigate).not.toHaveBeenCalled();
  });

  it('401 sa tuđe adrese ne briše sesiju', () => {
    client.get('https://example.com/data').subscribe({ error: () => undefined });
    http.expectOne('https://example.com/data').flush({}, UNAUTHORIZED);

    expect(localStorage.getItem('token')).toBe('jwt-token');
  });
});
