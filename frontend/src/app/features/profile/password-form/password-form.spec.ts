import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { environment } from '../../../../environments/environment';
import { PasswordForm } from './password-form';

const URL = `${environment.apiUrl}/users/me/password`;
const OLD = 'Staralozinka1';
const NEW = 'Novalozinka2';

describe('PasswordForm', () => {
  let fixture: ComponentFixture<PasswordForm>;
  let http: HttpTestingController;
  let root: HTMLElement;

  beforeEach(async () => {
    localStorage.setItem('token', 'stari-token');
    await TestBed.configureTestingModule({
      imports: [PasswordForm],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(PasswordForm);
    root = fixture.nativeElement;
    fixture.detectChanges();
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  const field = (id: string) => root.querySelector(`#${id}`) as HTMLInputElement;
  const errorsText = () => Array.from(root.querySelectorAll('.error')).map((e) => e.textContent).join('|');

  function type(id: string, value: string): void {
    const el = field(id);
    el.value = value;
    el.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  }

  function fill(current = OLD, next = NEW, confirm = next): void {
    type('current_password', current);
    type('new_password', next);
    type('confirm_password', confirm);
  }

  function submit(): void {
    (root.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  it('prazan formular se ne šalje i prikazuje obavezna polja', () => {
    submit();
    http.expectNone(URL);
    expect(root.querySelectorAll('.error').length).toBe(3);
    expect(errorsText()).toContain('Polje je obavezno.');
  });

  it('slaba nova lozinka se ne šalje', () => {
    fill(OLD, 'abc', 'abc');
    submit();
    http.expectNone(URL);
    expect(errorsText()).toContain('8 do 128 karaktera');
  });

  it('različite potvrde se ne šalju', () => {
    fill(OLD, NEW, 'Drugalozinka3');
    submit();
    http.expectNone(URL);
    expect(errorsText()).toContain('Lozinke se ne poklapaju.');
  });

  it('ista nova i trenutna lozinka se ne šalju', () => {
    fill(OLD, OLD, OLD);
    submit();
    http.expectNone(URL);
    expect(errorsText()).toContain('Nova lozinka mora biti različita od trenutne.');
  });

  it('šalje samo trenutnu i novu lozinku (bez potvrde)', () => {
    fill();
    submit();

    const req = http.expectOne(URL);
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({ current_password: OLD, new_password: NEW });
    req.flush({ message: 'ok', access_token: 'novi-token', token_type: 'Bearer' });
  });

  it('posle uspeha čuva novi token, prikazuje poruku i prazni polja', () => {
    fill();
    submit();
    http.expectOne(URL).flush({ message: 'ok', access_token: 'novi-token', token_type: 'Bearer' });
    fixture.detectChanges();

    expect(localStorage.getItem('token')).toBe('novi-token');
    expect(root.querySelector('.success')?.textContent).toContain('Lozinka je promenjena.');
    expect(field('current_password').value).toBe('');
    expect(field('new_password').value).toBe('');
    expect(root.querySelectorAll('.error').length).toBe(0);
  });

  it('dugme je onemogućeno dok zahtev traje i ne šalje duplo', () => {
    fill();
    submit();
    submit();

    expect((root.querySelector('button[type="submit"]') as HTMLButtonElement).disabled).toBeTrue();
    http.expectOne(URL).flush({ message: 'ok', access_token: 'novi-token', token_type: 'Bearer' });
  });

  it('pogrešna trenutna lozinka (400) prikazuje poruku uz polje, a token ostaje', () => {
    fill('pogresna1');
    submit();
    http.expectOne(URL).flush(
      { error: 'Neispravni podaci.', details: { current_password: ['Trenutna lozinka nije ispravna.'] } },
      { status: 400, statusText: 'Bad Request' },
    );
    fixture.detectChanges();

    expect(root.querySelector('.field:has(#current_password) .error')?.textContent).toContain('Trenutna lozinka nije ispravna.');
    expect(localStorage.getItem('token')).toBe('stari-token');
    expect(root.querySelector('.success')).toBeNull();
  });

  it('greška servera uz polje nestaje kad korisnik izmeni vrednost', () => {
    fill('pogresna1');
    submit();
    http.expectOne(URL).flush(
      { error: 'x', details: { current_password: ['Trenutna lozinka nije ispravna.'] } },
      { status: 400, statusText: 'Bad Request' },
    );
    fixture.detectChanges();

    type('current_password', OLD);
    expect(errorsText()).toBe('');
  });

  it('blokada posle tri pokušaja (429) prikazuje poruku servera', () => {
    fill('pogresna1');
    submit();
    http.expectOne(URL).flush(
      { error: 'Previše neuspešnih pokušaja. Pokušajte ponovo za 15 min.', retry_after: 900 },
      { status: 429, statusText: 'Too Many Requests' },
    );
    fixture.detectChanges();

    expect(root.querySelector('.alert')?.textContent).toContain('Pokušajte ponovo za 15 min.');
  });

  it('nedostupan server prikazuje opštu poruku', () => {
    fill();
    submit();
    http.expectOne(URL).error(new ProgressEvent('error'), { status: 0 });
    fixture.detectChanges();

    expect(root.querySelector('.alert')?.textContent).toContain('Server nije dostupan');
  });

  it('dugme „Prikaži lozinke“ prebacuje polja između skrivenog i vidljivog teksta', () => {
    expect(field('new_password').type).toBe('password');
    (root.querySelector('.actions .link') as HTMLButtonElement).click();
    fixture.detectChanges();

    expect(field('current_password').type).toBe('text');
    expect(field('new_password').type).toBe('text');
    expect(field('confirm_password').type).toBe('text');
  });
});
