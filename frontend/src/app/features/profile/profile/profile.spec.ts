import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { environment } from '../../../../environments/environment';
import { AuthService } from '../../../core/auth.service';
import { User } from '../../../core/models/user.model';
import { Profile } from './profile';

const API = environment.apiUrl;

const user: User = {
  id: 7, first_name: 'Ana', last_name: 'Anić', email: 'ana@example.com', birth_date: '2000-01-01',
  gender: 'female', country: 'Srbija', street: 'Ulica', street_number: '1', role: 'author',
  image_url: null, created_at: '2026-01-17T10:00:00+00:00',
};

describe('Profile', () => {
  let fixture: ComponentFixture<Profile>;
  let http: HttpTestingController;
  let auth: AuthService;
  let root: HTMLElement;

  beforeEach(async () => {
    localStorage.removeItem('token');
    await TestBed.configureTestingModule({
      imports: [Profile],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);
    auth = TestBed.inject(AuthService);
    auth.login({ email: 'ana@example.com', password: 'x' }).subscribe();
    http.expectOne(`${API}/auth/login`).flush({ access_token: 'jwt-token', token_type: 'Bearer', user });

    fixture = TestBed.createComponent(Profile);
    root = fixture.nativeElement;
    fixture.detectChanges();
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  const field = (id: string) => root.querySelector(`#${id}`) as HTMLInputElement | HTMLSelectElement;
  const saveButton = () => root.querySelector('button[type="submit"]') as HTMLButtonElement;
  const errorsText = () => Array.from(root.querySelectorAll('.error')).map((e) => e.textContent).join('|');

  function type(id: string, value: string): void {
    const el = field(id);
    el.value = value;
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input'));
    fixture.detectChanges();
  }

  function submit(): void {
    (root.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  function selectFile(file: File): void {
    const input = root.querySelector('#photo-input') as HTMLInputElement;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    input.dispatchEvent(new Event('change'));
    fixture.detectChanges();
  }

  describe('podaci', () => {
    it('popunjava formu podacima trenutnog korisnika', () => {
      expect(field('first_name').value).toBe('Ana');
      expect(field('last_name').value).toBe('Anić');
      expect(field('email').value).toBe('ana@example.com');
      expect(field('birth_date').value).toBe('2000-01-01');
      expect(field('gender').value).toBe('female');
      expect(field('country').value).toBe('Srbija');
      expect(field('street').value).toBe('Ulica');
      expect(field('street_number').value).toBe('1');
    });

    it('prikazuje ime, imejl, ulogu i datum registracije', () => {
      expect(root.querySelector('h1')?.textContent).toContain('Ana Anić');
      expect(root.querySelector('.identity')?.textContent).toContain('ana@example.com');
      expect(root.querySelector('.role')?.textContent).toBe('Autor');
      expect(root.querySelector('.identity')?.textContent).toContain('2026');
    });

    it('dugme „Sačuvaj“ je onemogućeno dok ništa nije izmenjeno', () => {
      expect(saveButton().disabled).toBeTrue();
      type('country', 'Hrvatska');
      expect(saveButton().disabled).toBeFalse();
    });

    it('neispravni podaci se ne šalju i prikazuju greške', () => {
      type('first_name', '');
      type('email', 'nije-imejl');
      submit();

      http.expectNone(`${API}/users/me`);
      expect(errorsText()).toContain('Polje je obavezno.');
      expect(errorsText()).toContain('Neispravan imejl.');
    });

    it('šalje samo podatke profila (bez uloge i slike), očišćene od razmaka', () => {
      type('first_name', '  Marija ');
      type('email', ' marija@example.com ');
      type('gender', 'other');
      type('country', 'Hrvatska');
      submit();

      const req = http.expectOne(`${API}/users/me`);
      expect(req.request.method).toBe('PUT');
      expect(req.request.body).toEqual({
        first_name: 'Marija', last_name: 'Anić', email: 'marija@example.com', birth_date: '2000-01-01',
        gender: 'other', country: 'Hrvatska', street: 'Ulica', street_number: '1',
      });
      req.flush(user);
    });

    it('posle uspeha prikazuje poruku, osvežava korisnika i vraća dugme u neaktivno', () => {
      type('first_name', 'Marija');
      submit();
      http.expectOne(`${API}/users/me`).flush({ ...user, first_name: 'Marija' });
      fixture.detectChanges();

      expect(root.querySelector('.success')?.textContent).toContain('Profil je sačuvan');
      expect(auth.currentUser()?.first_name).toBe('Marija');
      expect(root.querySelector('h1')?.textContent).toContain('Marija Anić');
      expect(saveButton().disabled).toBeTrue();
    });

    it('poruka o uspehu nestaje kad se krene sa novom izmenom', () => {
      type('first_name', 'Marija');
      submit();
      http.expectOne(`${API}/users/me`).flush({ ...user, first_name: 'Marija' });
      fixture.detectChanges();

      type('first_name', 'Mara');
      expect(root.querySelector('.success')).toBeNull();
    });

    it('409 prikazuje grešku uz imejl, koja nestaje kad se imejl izmeni', () => {
      type('email', 'zauzet@example.com');
      submit();
      http.expectOne(`${API}/users/me`).flush(
        { error: 'Korisnik sa ovim imejlom već postoji.' }, { status: 409, statusText: 'Conflict' });
      fixture.detectChanges();
      expect(errorsText()).toContain('Korisnik sa ovim imejlom već postoji.');

      type('email', 'slobodan@example.com');
      expect(errorsText()).toBe('');
    });

    it('400 mapira details na polja', () => {
      type('country', 'Hrvatska');
      submit();
      http.expectOne(`${API}/users/me`).flush(
        { error: 'Neispravni podaci.', details: { country: ['Loša država.'] } },
        { status: 400, statusText: 'Bad Request' });
      fixture.detectChanges();

      expect(errorsText()).toContain('Loša država.');
    });

    it('nedostupan server prikazuje opštu poruku', () => {
      type('country', 'Hrvatska');
      submit();
      http.expectOne(`${API}/users/me`).error(new ProgressEvent('error'), { status: 0 });
      fixture.detectChanges();

      expect(root.querySelector('.alert')?.textContent).toContain('Server nije dostupan');
    });

    it('„Odustani“ vraća sačuvane vrednosti', () => {
      type('country', 'Hrvatska');
      (root.querySelector('.actions .secondary') as HTMLButtonElement).click();
      fixture.detectChanges();

      expect(field('country').value).toBe('Srbija');
      expect(saveButton().disabled).toBeTrue();
    });
  });

  describe('profilna slika', () => {
    const png = () => new File([new Uint8Array(10)], 'ja.png', { type: 'image/png' });

    it('bez slike prikazuje inicijale', () => {
      expect(root.querySelector('.photo.initials')?.textContent?.trim()).toBe('AA');
      expect(root.querySelector('img.photo')).toBeNull();
      expect(root.querySelector('label.btn')?.textContent).toContain('Dodaj sliku');
    });

    it('fajl koji nije slika se odbija bez zahteva', () => {
      selectFile(new File(['tekst'], 'beleske.txt', { type: 'text/plain' }));
      http.expectNone(`${API}/users/me/image`);
      expect(root.querySelector('.error')?.textContent).toContain('JPEG, PNG i WEBP');
    });

    it('slika veća od 5 MB se odbija bez zahteva', () => {
      selectFile(new File([new Uint8Array(5 * 1024 * 1024 + 1)], 'velika.png', { type: 'image/png' }));
      http.expectNone(`${API}/users/me/image`);
      expect(root.querySelector('.error')?.textContent).toContain('5 MB');
    });

    it('ispravna slika se šalje, pa se prikazuje umesto inicijala', () => {
      const file = png();
      selectFile(file);

      const req = http.expectOne(`${API}/users/me/image`);
      expect(req.request.method).toBe('PUT');
      expect((req.request.body as FormData).get('image')).toBe(file);
      req.flush({ ...user, image_url: 'https://cdn/ja.png' });
      fixture.detectChanges();

      expect(root.querySelector('img.photo')?.getAttribute('src')).toBe('https://cdn/ja.png');
      expect(root.querySelector('.initials')).toBeNull();
      expect(root.querySelector('label.btn')?.textContent).toContain('Promeni sliku');
      expect(root.querySelector('.photo-actions .link')).not.toBeNull();
    });

    it('slanje slike ne briše nesačuvane izmene u formi', () => {
      type('country', 'Hrvatska');
      selectFile(png());
      http.expectOne(`${API}/users/me/image`).flush({ ...user, image_url: 'https://cdn/ja.png' });
      fixture.detectChanges();

      expect(field('country').value).toBe('Hrvatska');
    });

    it('greška servera se prikazuje, a stara slika ostaje', () => {
      selectFile(png());
      http.expectOne(`${API}/users/me/image`).flush(
        { error: 'Fajl nije ispravna slika.' }, { status: 400, statusText: 'Bad Request' });
      fixture.detectChanges();

      expect(root.querySelector('.error')?.textContent).toContain('Fajl nije ispravna slika.');
      expect(auth.currentUser()?.image_url).toBeNull();
    });

    it('„Ukloni sliku“ šalje DELETE i vraća inicijale', () => {
      selectFile(png());
      http.expectOne(`${API}/users/me/image`).flush({ ...user, image_url: 'https://cdn/ja.png' });
      fixture.detectChanges();

      (root.querySelector('.photo-actions .link') as HTMLButtonElement).click();
      const req = http.expectOne(`${API}/users/me/image`);
      expect(req.request.method).toBe('DELETE');
      req.flush({ ...user, image_url: null });
      fixture.detectChanges();

      expect(root.querySelector('img.photo')).toBeNull();
      expect(root.querySelector('.initials')).not.toBeNull();
    });
  });
});
