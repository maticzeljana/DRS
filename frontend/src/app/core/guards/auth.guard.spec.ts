import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { Observable, firstValueFrom, isObservable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { AuthService } from '../auth.service';
import { User, UserRole } from '../models/user.model';
import { authGuard, guestGuard, roleGuard } from './auth.guard';

const API = environment.apiUrl;
const route = {} as ActivatedRouteSnapshot;
const state = (url: string) => ({ url }) as RouterStateSnapshot;

function userWith(role: UserRole): User {
  return {
    id: 7, first_name: 'Ana', last_name: 'Anić', email: 'ana@example.com', birth_date: '2000-01-01',
    gender: 'female', country: 'Srbija', street: 'Ulica', street_number: '1', role,
    image_url: null, created_at: '2026-01-01T00:00:00+00:00',
  };
}

describe('guards', () => {
  let auth: AuthService;
  let router: Router;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.removeItem('token');
    TestBed.configureTestingModule({
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    auth = TestBed.inject(AuthService);
    router = TestBed.inject(Router);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  function loginAs(role: UserRole): void {
    auth.login({ email: 'ana@example.com', password: 'x' }).subscribe();
    http.expectOne(`${API}/auth/login`).flush({ access_token: 'jwt-token', token_type: 'Bearer', user: userWith(role) });
  }

  const run = (guard: typeof authGuard, url = '/catches/mine') =>
    TestBed.runInInjectionContext(() => guard(route, state(url)));
  const url = (tree: unknown) => router.serializeUrl(tree as UrlTree);

  describe('authGuard', () => {
    it('neprijavljenog vodi na prijavu uz returnUrl', () => {
      expect(url(run(authGuard))).toBe('/auth/login?returnUrl=%2Fcatches%2Fmine');
    });

    it('prijavljenom dozvoljava pristup', () => {
      loginAs('angler');
      expect(run(authGuard)).toBeTrue();
    });
  });

  describe('guestGuard', () => {
    it('gostu dozvoljava prijavu i registraciju', () => {
      expect(run(guestGuard)).toBeTrue();
    });

    it('prijavljenog vodi na početnu stranicu', () => {
      loginAs('angler');
      expect(url(run(guestGuard))).toBe('/locations');
    });
  });

  describe('roleGuard', () => {
    const guard = roleGuard('author');

    it('neprijavljenog vodi na prijavu', () => {
      expect(url(run(guard, '/locations/new'))).toBe('/auth/login?returnUrl=%2Flocations%2Fnew');
    });

    it('korisniku sa traženom ulogom dozvoljava pristup bez zahteva ka serveru', () => {
      loginAs('author');
      expect(run(guard)).toBeTrue();
      http.expectNone(`${API}/users/me`);
    });

    it('prihvata bilo koju od navedenih uloga', () => {
      loginAs('admin');
      expect(TestBed.runInInjectionContext(() => roleGuard('author', 'admin')(route, state('/x')))).toBeTrue();
    });

    async function denied(serverReply: () => void): Promise<unknown> {
      const result = run(guard, '/locations/new');
      expect(isObservable(result)).toBeTrue();
      const done = firstValueFrom(result as Observable<unknown>);
      serverReply();
      return done;
    }

    it('ribolovca bez uloge šalje na /forbidden posle provere uloge na serveru', async () => {
      loginAs('angler');
      const result = await denied(() => http.expectOne(`${API}/users/me`).flush(userWith('angler')));
      expect(url(result)).toBe('/forbidden');
    });

    it('ako je admin u međuvremenu odobrio ulogu, pristup se dozvoljava', async () => {
      loginAs('angler');
      const result = await denied(() => http.expectOne(`${API}/users/me`).flush(userWith('author')));
      expect(result).toBeTrue();
      expect(auth.hasRole('author')).toBeTrue();
    });

    it('ako token više ne važi (401), sesija se briše i vodi na prijavu', async () => {
      loginAs('angler');
      const result = await denied(() =>
        http.expectOne(`${API}/users/me`).flush({ error: 'x' }, { status: 401, statusText: 'Unauthorized' }),
      );
      expect(url(result)).toBe('/auth/login?returnUrl=%2Flocations%2Fnew');
      expect(auth.isLoggedIn()).toBeFalse();
      expect(auth.token()).toBeNull();
    });

    it('ako server ne radi, zadržava staru ulogu i odbija pristup', async () => {
      loginAs('angler');
      const result = await denied(() =>
        http.expectOne(`${API}/users/me`).error(new ProgressEvent('error'), { status: 0 }),
      );
      expect(url(result)).toBe('/forbidden');
      expect(auth.isLoggedIn()).toBeTrue();
    });
  });
});
