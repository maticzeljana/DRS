import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { environment } from '../../../../environments/environment';
import { Register } from './register';

const URL = `${environment.apiUrl}/auth/register`;

describe('Register', () => {
  let fixture: ComponentFixture<Register>;
  let http: HttpTestingController;
  let root: HTMLElement;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Register],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    fixture = TestBed.createComponent(Register);
    http = TestBed.inject(HttpTestingController);
    root = fixture.nativeElement;
    fixture.detectChanges();
  });

  afterEach(() => http.verify());

  function field(id: string): HTMLInputElement | HTMLSelectElement {
    return root.querySelector(`#${id}`) as HTMLInputElement | HTMLSelectElement;
  }

  function type(id: string, value: string): void {
    const el = field(id);
    el.value = value;
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input'));
  }

  function fillValid(): void {
    type('first_name', 'Željana');
    type('last_name', 'Đurđević');
    type('email', '  Zeljana@Example.com ');
    type('password', 'Lozinka123');
    type('confirm_password', 'Lozinka123');
    type('birth_date', '1999-05-17');
    type('gender', 'female');
    type('country', 'Srbija');
    type('street', 'Njegoševa');
    type('street_number', '12a');
    fixture.detectChanges();
  }

  function submit(): void {
    (root.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  function errorsText(): string {
    return Array.from(root.querySelectorAll('.error'))
      .map((e) => e.textContent)
      .join('|');
  }

  it('prazan formular se ne šalje i prikazuje greške za obavezna polja', () => {
    submit();

    http.expectNone(URL);
    expect(root.querySelectorAll('.error').length).toBe(10);
    expect(errorsText()).toContain('Polje je obavezno.');
  });

  it('ne šalje zahtev kad se lozinke ne poklapaju', () => {
    fillValid();
    type('confirm_password', 'Druga1234');
    submit();

    http.expectNone(URL);
    expect(errorsText()).toContain('Lozinke se ne poklapaju.');
  });

  it('šalje očišćene podatke bez confirm_password', () => {
    fillValid();
    submit();

    const req = http.expectOne(URL);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      first_name: 'Željana',
      last_name: 'Đurđević',
      email: 'Zeljana@Example.com',
      password: 'Lozinka123',
      birth_date: '1999-05-17',
      gender: 'female',
      country: 'Srbija',
      street: 'Njegoševa',
      street_number: '12a',
    });
    expect('confirm_password' in req.request.body).toBeFalse();
    expect('role' in req.request.body).toBeFalse();
    req.flush({});
  });

  it('onemogućava dugme dok zahtev traje i ne šalje duplo', () => {
    fillValid();
    submit();
    submit();

    const button = root.querySelector('button[type="submit"]') as HTMLButtonElement;
    expect(button.disabled).toBeTrue();
    http.expectOne(URL).flush({});
  });

  it('nudi link ka prijavi na formi i posle uspešne registracije', () => {
    expect(root.querySelector('.switch a')?.getAttribute('href')).toBe('/auth/login');

    fillValid();
    submit();
    http.expectOne(URL).flush({ id: 1, first_name: 'Ž', email: 'z@example.com' });
    fixture.detectChanges();

    expect(root.querySelector('.success a')?.getAttribute('href')).toBe('/auth/login');
  });

  it('nakon uspeha prikazuje poruku sa imenom i imejlom', () => {
    fillValid();
    submit();
    http.expectOne(URL).flush({ id: 1, first_name: 'Željana', email: 'zeljana@example.com' });
    fixture.detectChanges();

    expect(root.querySelector('.success')?.textContent).toContain('Željana');
    expect(root.querySelector('.success')?.textContent).toContain('zeljana@example.com');
    expect(root.querySelector('form')).toBeNull();
  });

  it('409 prikazuje grešku uz polje imejl', () => {
    fillValid();
    submit();
    http
      .expectOne(URL)
      .flush({ error: 'Korisnik sa ovim imejlom već postoji.' }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();

    expect(errorsText()).toContain('Korisnik sa ovim imejlom već postoji.');
    expect(root.querySelector('.success')).toBeNull();
  });

  it('greška serverskog polja nestaje kad korisnik izmeni vrednost', () => {
    fillValid();
    submit();
    http.expectOne(URL).flush({ error: 'x' }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    type('email', 'novi@example.com');
    fixture.detectChanges();

    expect(errorsText()).toBe('');
  });

  it('400 mapira details na odgovarajuća polja', () => {
    fillValid();
    submit();
    http.expectOne(URL).flush(
      { error: 'Neispravni podaci.', details: { password: ['Slaba lozinka.'], country: ['Loša država.'] } },
      { status: 400, statusText: 'Bad Request' },
    );
    fixture.detectChanges();

    expect(errorsText()).toContain('Slaba lozinka.');
    expect(errorsText()).toContain('Loša država.');
  });

  it('nedostupan server prikazuje opštu poruku', () => {
    fillValid();
    submit();
    http.expectOne(URL).error(new ProgressEvent('error'), { status: 0 });
    fixture.detectChanges();

    expect(root.querySelector('.alert')?.textContent).toContain('Server nije dostupan');
  });

  it('"Registruj još jedan nalog" vraća prazan formular', () => {
    fillValid();
    submit();
    http.expectOne(URL).flush({ id: 1, first_name: 'Ž', email: 'z@example.com' });
    fixture.detectChanges();
    (root.querySelector('.secondary') as HTMLButtonElement).click();
    fixture.detectChanges();

    expect(field('first_name').value).toBe('');
    expect(root.querySelector('.error')).toBeNull();
  });
});
