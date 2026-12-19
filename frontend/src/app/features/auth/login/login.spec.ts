import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { environment } from '../../../../environments/environment';
import { AuthService } from '../../../core/auth.service';
import { User } from '../../../core/models/user.model';
import { Login } from './login';

const URL = `${environment.apiUrl}/auth/login`;

const user: User = {
  id: 7, first_name: 'Ana', last_name: 'Anić', email: 'ana@example.com', birth_date: '2000-01-01',
  gender: 'female', country: 'Srbija', street: 'Ulica', street_number: '1', role: 'author',
  image_url: null, created_at: '2026-01-01T00:00:00+00:00',
};
const loginResponse = { access_token: 'jwt-token', token_type: 'Bearer', user };

describe('Login', () => {
  let fixture: ComponentFixture<Login>;
  let http: HttpTestingController;
  let router: Router;
  let navigateByUrl: jasmine.Spy;
  let root: HTMLElement;

  async function setup(query = ''): Promise<void> {
    await TestBed.configureTestingModule({
      imports: [Login],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
    if (query) await router.navigateByUrl(`/?${query}`);
    navigateByUrl = spyOn(router, 'navigateByUrl').and.resolveTo(true);

    fixture = TestBed.createComponent(Login);
    root = fixture.nativeElement;
    fixture.detectChanges();
  }

  beforeEach(() => localStorage.removeItem('token'));
  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  function type(id: string, value: string): void {
    const el = root.querySelector(`#${id}`) as HTMLInputElement;
    el.value = value;
    el.dispatchEvent(new Event('input'));
  }

  function submit(): void {
    (root.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  function fillValid(): void {
    type('email', '  Ana@Example.com ');
    type('password', 'Lozinka123');
    fixture.detectChanges();
  }

  const errorsText = () =>
    Array.from(root.querySelectorAll('.error')).map((e) => e.textContent).join('|');

  it('prazan formular se ne šalje i prikazuje obavezna polja', async () => {
    await setup();
    submit();

    http.expectNone(URL);
    expect(root.querySelectorAll('.error').length).toBe(2);
    expect(errorsText()).toContain('Polje je obavezno.');
  });

  it('neispravan imejl se ne šalje', async () => {
    await setup();
    type('email', 'nije-imejl');
    type('password', 'x');
    submit();

    http.expectNone(URL);
    expect(errorsText()).toContain('Neispravan imejl.');
  });

  it('šalje očišćen imejl i lozinku, pa vodi na /locations', async () => {
    await setup();
    fillValid();
    submit();

    const req = http.expectOne(URL);
    expect(req.request.body).toEqual({ email: 'Ana@Example.com', password: 'Lozinka123' });
    req.flush(loginResponse);

    expect(navigateByUrl).toHaveBeenCalledWith('/locations');
    expect(TestBed.inject(AuthService).currentUser()?.id).toBe(7);
  });

  it('posle prijave vodi na returnUrl', async () => {
    await setup('returnUrl=%2Fcatches%2Fmine');
    fillValid();
    submit();
    http.expectOne(URL).flush(loginResponse);

    expect(navigateByUrl).toHaveBeenCalledWith('/catches/mine');
  });

  for (const bad of ['//evil.com', 'https://evil.com', '/auth/login', 'javascript:alert(1)']) {
    it(`ignoriše nebezbedan returnUrl: ${bad}`, async () => {
      await setup(`returnUrl=${encodeURIComponent(bad)}`);
      fillValid();
      submit();
      http.expectOne(URL).flush(loginResponse);

      expect(navigateByUrl).toHaveBeenCalledWith('/locations');
    });
  }

  it('pogrešni kredencijali (401) prikazuju poruku servera i ostaju na formi', async () => {
    await setup();
    fillValid();
    submit();
    http.expectOne(URL).flush({ error: 'Pogrešan imejl ili lozinka.' }, { status: 401, statusText: 'Unauthorized' });
    fixture.detectChanges();

    expect(root.querySelector('.alert')?.textContent).toContain('Pogrešan imejl ili lozinka.');
    expect(navigateByUrl).not.toHaveBeenCalled();
    expect(localStorage.getItem('token')).toBeNull();
    expect(root.querySelector('form')).not.toBeNull();
  });

  it('400 mapira details na polja', async () => {
    await setup();
    fillValid();
    submit();
    http.expectOne(URL).flush(
      { error: 'Neispravni podaci.', details: { email: ['Loš imejl.'] } },
      { status: 400, statusText: 'Bad Request' },
    );
    fixture.detectChanges();

    expect(errorsText()).toContain('Loš imejl.');
  });

  it('nedostupan server prikazuje opštu poruku', async () => {
    await setup();
    fillValid();
    submit();
    http.expectOne(URL).error(new ProgressEvent('error'), { status: 0 });
    fixture.detectChanges();

    expect(root.querySelector('.alert')?.textContent).toContain('Server nije dostupan');
  });

  it('dugme je onemogućeno dok zahtev traje i ne šalje duplo', async () => {
    await setup();
    fillValid();
    submit();
    submit();

    expect((root.querySelector('button[type="submit"]') as HTMLButtonElement).disabled).toBeTrue();
    http.expectOne(URL).flush(loginResponse);
  });

  describe('blokada posle tri neuspešna pokušaja (429)', () => {
    const blocked = (retryAfter?: number) => ({
      error: 'Previše neuspešnih pokušaja prijave. Pokušajte ponovo za 2 min.',
      ...(retryAfter ? { retry_after: retryAfter } : {}),
    });
    const tooMany = { status: 429, statusText: 'Too Many Requests' };

    beforeEach(() => jasmine.clock().install());
    afterEach(() => jasmine.clock().uninstall());

    it('prikazuje odbrojavanje i onemogućava dugme dok blokada traje', async () => {
      await setup();
      fillValid();
      submit();
      http.expectOne(URL).flush(blocked(90), tooMany);
      fixture.detectChanges();

      expect(root.querySelector('.alert')?.textContent).toContain('1:30');
      expect((root.querySelector('button[type="submit"]') as HTMLButtonElement).disabled).toBeTrue();

      jasmine.clock().tick(30_000);
      fixture.detectChanges();
      expect(root.querySelector('.alert')?.textContent).toContain('1:00');
    });

    it('ne šalje zahtev dok blokada traje', async () => {
      await setup();
      fillValid();
      submit();
      http.expectOne(URL).flush(blocked(60), tooMany);
      fixture.detectChanges();

      submit();
      http.expectNone(URL);
    });

    it('kad blokada istekne, poruka nestaje i dugme se vraća', async () => {
      await setup();
      fillValid();
      submit();
      http.expectOne(URL).flush(blocked(3), tooMany);
      fixture.detectChanges();

      jasmine.clock().tick(3_000);
      fixture.detectChanges();

      expect(root.querySelector('.alert')).toBeNull();
      expect((root.querySelector('button[type="submit"]') as HTMLButtonElement).disabled).toBeFalse();
    });

    it('bez retry_after prikazuje poruku servera', async () => {
      await setup();
      fillValid();
      submit();
      http.expectOne(URL).flush(blocked(), tooMany);
      fixture.detectChanges();

      expect(root.querySelector('.alert')?.textContent).toContain('Pokušajte ponovo za 2 min.');
      expect((root.querySelector('button[type="submit"]') as HTMLButtonElement).disabled).toBeFalse();
    });
  });

  it('prikazuje obaveštenje kad je sesija istekla', async () => {
    await setup('reason=expired');
    expect(root.querySelector('.notice')?.textContent).toContain('Sesija je istekla');
  });

  it('ako je korisnik već prijavljen nudi nastavak i odjavu', async () => {
    await setup();
    TestBed.inject(AuthService).login({ email: 'ana@example.com', password: 'x' }).subscribe();
    http.expectOne(URL).flush(loginResponse);
    fixture.detectChanges();

    expect(root.querySelector('.already')?.textContent).toContain('Ana Anić');
    expect(root.querySelector('form')).toBeNull();

    (root.querySelector('button.secondary') as HTMLButtonElement).click();
    fixture.detectChanges();

    // Server stavlja token na crnu listu; forma se vraća odmah, ne čeka odgovor.
    const logoutReq = http.expectOne(`${environment.apiUrl}/auth/logout`);
    expect(logoutReq.request.headers.get('Authorization')).toBe('Bearer jwt-token');
    logoutReq.flush({ message: 'ok' });

    expect(TestBed.inject(AuthService).currentUser()).toBeNull();
    expect(localStorage.getItem('token')).toBeNull();
    expect(root.querySelector('form')).not.toBeNull();
  });
});
