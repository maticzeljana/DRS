import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Component } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { environment } from '../../../environments/environment';
import { AuthService } from '../auth.service';
import { User, UserRole } from '../models/user.model';
import { Layout } from './layout';

const API = environment.apiUrl;

@Component({ template: '' })
class Dummy {}

function userWith(role: UserRole): User {
  return {
    id: 7, first_name: 'Ana', last_name: 'Anić', email: 'ana@example.com', birth_date: '2000-01-01',
    gender: 'female', country: 'Srbija', street: 'Ulica', street_number: '1', role,
    image_url: null, created_at: '2026-01-01T00:00:00+00:00',
  };
}

describe('Layout', () => {
  let fixture: ComponentFixture<Layout>;
  let http: HttpTestingController;
  let auth: AuthService;
  let router: Router;
  let root: HTMLElement;

  beforeEach(async () => {
    localStorage.removeItem('token');
    await TestBed.configureTestingModule({
      imports: [Layout],
      providers: [
        provideRouter([
          { path: 'locations', component: Dummy },
          { path: 'locations/new', component: Dummy },
          { path: 'locations/:id', component: Dummy },
          { path: 'catches/mine', component: Dummy },
          { path: 'auth/login', component: Dummy },
        ]),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
    auth = TestBed.inject(AuthService);
    router = TestBed.inject(Router);
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  function create(role: UserRole): void {
    auth.login({ email: 'ana@example.com', password: 'x' }).subscribe();
    http.expectOne(`${API}/auth/login`).flush({ access_token: 'jwt-token', token_type: 'Bearer', user: userWith(role) });
    fixture = TestBed.createComponent(Layout);
    root = fixture.nativeElement;
    fixture.detectChanges();
  }

  const links = () => Array.from(root.querySelectorAll('nav a')).map((a) => a.textContent!.trim());
  const active = () => Array.from(root.querySelectorAll('nav a.active')).map((a) => a.textContent!.trim());

  it('ribolovac vidi samo opšte stavke', () => {
    create('angler');
    expect(links()).toEqual(['Lokacije', 'Moji ulovi']);
  });

  it('autor vidi i „Dodaj lokaciju“', () => {
    create('author');
    expect(links()).toEqual(['Lokacije', 'Dodaj lokaciju', 'Moji ulovi']);
  });

  it('stavke se ažuriraju kad se uloga promeni, bez novog učitavanja stranice', () => {
    create('angler');
    expect(links()).not.toContain('Dodaj lokaciju');

    auth.refreshUser().subscribe();
    http.expectOne(`${API}/users/me`).flush(userWith('author'));
    fixture.detectChanges();

    expect(links()).toContain('Dodaj lokaciju');
    expect(root.querySelector('.role')?.textContent).toContain('Autor');
  });

  it('prikazuje ime, inicijale i naziv uloge', () => {
    create('admin');
    expect(root.querySelector('.who strong')?.textContent).toBe('Ana Anić');
    expect(root.querySelector('.avatar')?.textContent?.trim()).toBe('AA');
    expect(root.querySelector('.role')?.textContent).toContain('Administrator');
  });

  it('označava aktivnu stavku, i na podstranicama', async () => {
    create('author');
    await router.navigateByUrl('/locations/5');
    fixture.detectChanges();
    expect(active()).toEqual(['Lokacije']);

    await router.navigateByUrl('/catches/mine');
    fixture.detectChanges();
    expect(active()).toEqual(['Moji ulovi']);
  });

  it('„Dodaj lokaciju“ ne označava istovremeno i „Lokacije“', async () => {
    create('author');
    await router.navigateByUrl('/locations/new');
    fixture.detectChanges();
    expect(active()).toEqual(['Dodaj lokaciju']);
  });

  it('odjava: briše sesiju, javlja serveru i vodi na prijavu', async () => {
    create('angler');
    const navigate = spyOn(router, 'navigate').and.resolveTo(true);

    (root.querySelector('.logout') as HTMLButtonElement).click();

    const req = http.expectOne(`${API}/auth/logout`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer jwt-token');
    req.flush({ message: 'ok' });
    expect(auth.isLoggedIn()).toBeFalse();
    expect(auth.token()).toBeNull();
    expect(navigate).toHaveBeenCalledWith(['/auth/login']);
  });

  it('dugme za meni otvara i zatvara navigaciju na malim ekranima', () => {
    create('angler');
    const burger = root.querySelector('.burger') as HTMLButtonElement;
    const menu = root.querySelector('.menu') as HTMLElement;

    burger.click();
    fixture.detectChanges();
    expect(menu.classList.contains('open')).toBeTrue();
    expect(burger.getAttribute('aria-expanded')).toBe('true');

    burger.click();
    fixture.detectChanges();
    expect(menu.classList.contains('open')).toBeFalse();
  });
});
