import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { environment } from '../environments/environment';
import { routes } from './app.routes';
import { AuthService } from './core/auth.service';
import { User, UserRole } from './core/models/user.model';

const API = environment.apiUrl;

function userWith(role: UserRole): User {
  return {
    id: 7, first_name: 'Ana', last_name: 'Anić', email: 'ana@example.com', birth_date: '2000-01-01',
    gender: 'female', country: 'Srbija', street: 'Ulica', street_number: '1', role,
    image_url: null, created_at: '2026-01-01T00:00:00+00:00',
  };
}

describe('rute aplikacije (guard-ovi i layout)', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;

  beforeEach(async () => {
    localStorage.removeItem('token');
    TestBed.configureTestingModule({
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    harness = await RouterTestingHarness.create();
  });

  afterEach(() => localStorage.removeItem('token'));

  function loginAs(role: UserRole): void {
    TestBed.inject(AuthService).login({ email: 'ana@example.com', password: 'x' }).subscribe();
    http.expectOne(`${API}/auth/login`).flush({ access_token: 'jwt-token', token_type: 'Bearer', user: userWith(role) });
  }

  async function nextRequest(urlEnd: string) {
    for (let i = 0; i < 100; i++) {
      const [req] = http.match((r) => r.url.endsWith(urlEnd));
      if (req) return req;
      await new Promise((resolve) => setTimeout(resolve, 20));
    }
    throw new Error(`Zahtev ${urlEnd} nije poslat`);
  }

  const page = () => harness.fixture.nativeElement as HTMLElement;

  const answerPageRequests = () => http.match(() => true).forEach((r) => !r.cancelled && r.flush([]));

  it('neprijavljen korisnik sa bilo koje zaštićene adrese ide na prijavu, uz returnUrl', async () => {
    await harness.navigateByUrl('/catches/mine');
    const router = TestBed.inject(Router);
    expect(router.url).toBe('/auth/login?returnUrl=%2Fcatches%2Fmine');
    expect(page().textContent).toContain('Prijava');
  });

  it('prijavljen korisnik na prijavi/registraciji vraća se na lokacije', async () => {
    loginAs('angler');
    await harness.navigateByUrl('/auth/login');
    answerPageRequests();
    const router = TestBed.inject(Router);
    expect(router.url).toBe('/locations');
  });

  it('prijavljen korisnik vidi layout sa navigacijom', async () => {
    loginAs('angler');
    await harness.navigateByUrl('/locations');
    answerPageRequests();
    expect(page().querySelector('app-layout nav')).not.toBeNull();
  });

  it('ribolovac na /locations/new završava na stranici „Nemate pristup“', async () => {
    loginAs('angler');
    const nav = harness.navigateByUrl('/locations/new');
    (await nextRequest('/users/me')).flush(userWith('angler'));
    await nav;
    answerPageRequests();
    const router = TestBed.inject(Router);
    expect(router.url).toBe('/forbidden');
    expect(page().textContent).toContain('Nemate pristup');
  });

  it('autor otvara formu za novu lokaciju', async () => {
    loginAs('author');
    await harness.navigateByUrl('/locations/new');
    answerPageRequests();
    const router = TestBed.inject(Router);
    expect(router.url).toBe('/locations/new');
    expect(page().querySelector('app-location-form')).not.toBeNull();
  });

  it('prijavljen korisnik otvara svoj profil sa popunjenim podacima', async () => {
    loginAs('author');
    await harness.navigateByUrl('/profile');
    answerPageRequests();
    expect(page().querySelector('app-profile')).not.toBeNull();
    expect((page().querySelector('#first_name') as HTMLInputElement).value).toBe('Ana');
  });

  it('nepoznata adresa prikazuje stranicu „nije pronađena“ unutar layout-a', async () => {
    loginAs('angler');
    await harness.navigateByUrl('/nema-takve-stranice');
    answerPageRequests();
    expect(page().textContent).toContain('Stranica nije pronađena');
    expect(page().querySelector('app-layout')).not.toBeNull();
  });
});
