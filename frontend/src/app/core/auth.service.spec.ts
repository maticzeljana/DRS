import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';
import { RegisterRequest } from './models/auth.model';

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  const payload: RegisterRequest = {
    first_name: 'Ana',
    last_name: 'Anić',
    email: 'ana@example.com',
    password: 'Lozinka123',
    birth_date: '2000-01-01',
    gender: 'female',
    country: 'Srbija',
    street: 'Ulica',
    street_number: '1',
  };

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('register šalje POST na /auth/register sa telom zahteva', () => {
    service.register(payload).subscribe();

    const req = http.expectOne(`${environment.apiUrl}/auth/register`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(payload);
    req.flush({});
  });
});
