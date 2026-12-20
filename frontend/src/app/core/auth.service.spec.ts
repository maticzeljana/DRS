import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';
import { RegisterRequest } from './models/auth.model';
import { User } from './models/user.model';

const API = environment.apiUrl;

const user: User = {
  id: 7,
  first_name: 'Ana',
  last_name: 'Anić',
  email: 'ana@example.com',
  birth_date: '2000-01-01',
  gender: 'female',
  country: 'Srbija',
  street: 'Ulica',
  street_number: '1',
  role: 'author',
  image_url: null,
  created_at: '2026-01-01T00:00:00+00:00',
};

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.removeItem('token');
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  it('register šalje POST na /auth/register', () => {
    const payload: RegisterRequest = {
      first_name: 'Ana', last_name: 'Anić', email: 'ana@example.com', password: 'Lozinka123',
      birth_date: '2000-01-01', gender: 'female', country: 'Srbija', street: 'Ulica', street_number: '1',
    };
    service.register(payload).subscribe();

    const req = http.expectOne(`${API}/auth/register`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(payload);
    req.flush({});
  });

  describe('login', () => {
    it('šalje kredencijale, čuva token i postavlja trenutnog korisnika', () => {
      let result: User | undefined;
      service.login({ email: 'ana@example.com', password: 'Lozinka123' }).subscribe((u) => (result = u));

      const req = http.expectOne(`${API}/auth/login`);
      expect(req.request.method).toBe('POST');
      expect(req.request.body).toEqual({ email: 'ana@example.com', password: 'Lozinka123' });
      req.flush({ access_token: 'jwt-token', token_type: 'Bearer', user });

      expect(result).toEqual(user);
      expect(service.token()).toBe('jwt-token');
      expect(service.currentUser()?.id).toBe(7);
      expect(service.isLoggedIn()).toBeTrue();
    });

    it('pri grešci ne čuva token i ne postavlja korisnika', () => {
      service.login({ email: 'ana@example.com', password: 'x' }).subscribe({ error: () => undefined });
      http.expectOne(`${API}/auth/login`).flush({ error: 'Pogrešan imejl ili lozinka.' }, { status: 401, statusText: 'Unauthorized' });

      expect(service.token()).toBeNull();
      expect(service.currentUser()).toBeNull();
      expect(service.isLoggedIn()).toBeFalse();
    });
  });

  describe('logout', () => {
    function loginFirst(): void {
      service.login({ email: 'ana@example.com', password: 'Lozinka123' }).subscribe();
      http.expectOne(`${API}/auth/login`).flush({ access_token: 'jwt-token', token_type: 'Bearer', user });
    }

    it('odmah briše token i korisnika, a serveru šalje odjavu sa starim tokenom', () => {
      loginFirst();

      service.logout();

      expect(service.token()).toBeNull();
      expect(service.currentUser()).toBeNull();
      const req = http.expectOne(`${API}/auth/logout`);
      expect(req.request.method).toBe('POST');
      expect(req.request.headers.get('Authorization')).toBe('Bearer jwt-token');
      req.flush({ message: 'ok' });
    });

    it('bez tokena ne šalje zahtev', () => {
      service.logout();
      http.expectNone(`${API}/auth/logout`);
    });

    it('greška servera ne sprečava odjavu na klijentu', () => {
      loginFirst();
      service.logout();
      http.expectOne(`${API}/auth/logout`).flush({ error: 'x' }, { status: 503, statusText: 'Unavailable' });

      expect(service.token()).toBeNull();
      expect(service.currentUser()).toBeNull();
    });
  });

  it('clearSession briše sesiju samo na klijentu, bez poziva serveru', () => {
    service.login({ email: 'ana@example.com', password: 'Lozinka123' }).subscribe();
    http.expectOne(`${API}/auth/login`).flush({ access_token: 'jwt-token', token_type: 'Bearer', user });

    service.clearSession();

    expect(service.token()).toBeNull();
    expect(service.currentUser()).toBeNull();
    http.expectNone(`${API}/auth/logout`);
  });

  describe('profil', () => {
    const update = {
      first_name: 'Marija', last_name: 'Marić', email: 'marija@example.com', birth_date: '1995-05-05',
      gender: 'other' as const, country: 'Hrvatska', street: 'Nova', street_number: '22b',
    };

    it('updateProfile šalje PUT /users/me i postavlja ažuriranog korisnika', () => {
      let result: User | undefined;
      service.updateProfile(update).subscribe((u) => (result = u));

      const req = http.expectOne(`${API}/users/me`);
      expect(req.request.method).toBe('PUT');
      expect(req.request.body).toEqual(update);
      req.flush({ ...user, ...update });

      expect(result?.first_name).toBe('Marija');
      expect(service.currentUser()?.email).toBe('marija@example.com');
    });

    it('uploadProfileImage šalje fajl kao multipart u polju "image"', () => {
      const file = new File(['x'], 'ja.png', { type: 'image/png' });
      service.uploadProfileImage(file).subscribe();

      const req = http.expectOne(`${API}/users/me/image`);
      expect(req.request.method).toBe('PUT');
      expect((req.request.body as FormData).get('image')).toBe(file);
      req.flush({ ...user, image_url: 'https://cdn/ja.png' });

      expect(service.currentUser()?.image_url).toBe('https://cdn/ja.png');
    });

    it('removeProfileImage šalje DELETE i briše sliku trenutnog korisnika', () => {
      service.removeProfileImage().subscribe();
      const req = http.expectOne(`${API}/users/me/image`);
      expect(req.request.method).toBe('DELETE');
      req.flush({ ...user, image_url: null });

      expect(service.currentUser()?.image_url).toBeNull();
    });

    it('greška pri izmeni ne menja trenutnog korisnika', () => {
      localStorage.setItem('token', 'jwt-token');
      service.restoreSession();
      http.expectOne(`${API}/users/me`).flush(user);

      service.updateProfile(update).subscribe({ error: () => undefined });
      http.expectOne(`${API}/users/me`).flush({ error: 'x' }, { status: 409, statusText: 'Conflict' });

      expect(service.currentUser()?.first_name).toBe('Ana');
    });
  });

  describe('changePassword', () => {
    it('šalje PUT /users/me/password i čuva novi token', () => {
      localStorage.setItem('token', 'stari-token');
      let done = false;
      service.changePassword({ current_password: 'Stara1234', new_password: 'Nova12345' }).subscribe(() => (done = true));

      const req = http.expectOne(`${API}/users/me/password`);
      expect(req.request.method).toBe('PUT');
      expect(req.request.body).toEqual({ current_password: 'Stara1234', new_password: 'Nova12345' });
      req.flush({ message: 'ok', access_token: 'novi-token', token_type: 'Bearer' });

      expect(done).toBeTrue();
      expect(service.token()).toBe('novi-token');
    });

    it('pri grešci zadržava postojeći token', () => {
      localStorage.setItem('token', 'stari-token');
      service.changePassword({ current_password: 'x', new_password: 'Nova12345' }).subscribe({ error: () => undefined });
      http.expectOne(`${API}/users/me/password`).flush({ error: 'x' }, { status: 400, statusText: 'Bad Request' });

      expect(service.token()).toBe('stari-token');
    });
  });

  describe('refreshUser', () => {
    it('učitava svežeg korisnika i postavlja ga kao trenutnog', () => {
      let result: User | null | undefined;
      service.refreshUser().subscribe((u) => (result = u));
      http.expectOne(`${API}/users/me`).flush({ ...user, role: 'admin' });

      expect(result?.role).toBe('admin');
      expect(service.currentUser()?.role).toBe('admin');
    });

    it('401 briše sesiju i emituje null', () => {
      localStorage.setItem('token', 'stari-token');
      let result: User | null | undefined;
      service.refreshUser().subscribe((u) => (result = u));
      http.expectOne(`${API}/users/me`).flush({ error: 'x' }, { status: 401, statusText: 'Unauthorized' });

      expect(result).toBeNull();
      expect(service.token()).toBeNull();
    });

    it('na grešku servera zadržava postojeće stanje', () => {
      localStorage.setItem('token', 'jwt-token');
      service.refreshUser().subscribe();
      http.expectOne(`${API}/users/me`).flush({ error: 'x' }, { status: 500, statusText: 'Server Error' });

      expect(service.token()).toBe('jwt-token');
    });
  });

  describe('restoreSession', () => {
    it('bez tokena ne šalje zahtev', async () => {
      await service.restoreSession();
      http.expectNone(`${API}/users/me`);
      expect(service.currentUser()).toBeNull();
    });

    it('sa tokenom učitava korisnika sa servera', async () => {
      localStorage.setItem('token', 'jwt-token');
      const done = service.restoreSession();
      http.expectOne(`${API}/users/me`).flush(user);
      await done;

      expect(service.currentUser()).toEqual(user);
    });

    it('401 briše nevažeći token', async () => {
      localStorage.setItem('token', 'stari-token');
      const done = service.restoreSession();
      http.expectOne(`${API}/users/me`).flush({ error: 'x' }, { status: 401, statusText: 'Unauthorized' });
      await done;

      expect(service.token()).toBeNull();
      expect(service.currentUser()).toBeNull();
    });

    it('kad server ne radi zadržava token', async () => {
      localStorage.setItem('token', 'jwt-token');
      const done = service.restoreSession();
      http.expectOne(`${API}/users/me`).error(new ProgressEvent('error'), { status: 0 });
      await done;

      expect(service.token()).toBe('jwt-token');
      expect(service.currentUser()).toBeNull();
    });
  });

  it('hasRole proverava ulogu trenutnog korisnika', async () => {
    expect(service.hasRole('author')).toBeFalse();

    localStorage.setItem('token', 'jwt-token');
    const done = service.restoreSession();
    http.expectOne(`${API}/users/me`).flush(user);
    await done;

    expect(service.hasRole('author')).toBeTrue();
    expect(service.hasRole('admin', 'author')).toBeTrue();
    expect(service.hasRole('admin')).toBeFalse();
  });
});
