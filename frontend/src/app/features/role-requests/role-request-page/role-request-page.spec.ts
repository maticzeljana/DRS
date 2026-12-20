import {
  provideHttpClient,
  withInterceptors,
} from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { environment } from '../../../../environments/environment';
import { AuthService } from '../../../core/auth.service';
import { authInterceptor } from '../../../core/auth.interceptor';
import { UserRole } from '../../../core/models/user.model';
import { RoleRequest } from '../role-request.model';
import { RoleRequestPage } from './role-request-page';

const URL = `${environment.apiUrl}/role-requests`;

const pending: RoleRequest = {
  id: 1,
  user_id: 7,
  status: 'pending',
  reject_reason: null,
  created_at: '2026-12-19T18:00:00Z',
};

describe('RoleRequestPage', () => {
  let fixture: ComponentFixture<RoleRequestPage>;
  let http: HttpTestingController;
  let root: HTMLElement;

  let role: UserRole;
  let restoreSession: jasmine.Spy;

  beforeEach(async () => {
    role = 'angler';

    restoreSession = jasmine
      .createSpy('restoreSession')
      .and.returnValue(Promise.resolve());

    await TestBed.configureTestingModule({
      imports: [RoleRequestPage],
      providers: [
        provideRouter([]),
        provideHttpClient(
          withInterceptors([authInterceptor]),
        ),
        provideHttpClientTesting(),
        {
          provide: AuthService,
          useValue: {
            token: () => 'test-jwt',
            hasRole: (...roles: UserRole[]) =>
              roles.includes(role),
            restoreSession,
            clearSession: jasmine.createSpy('clearSession'),
          },
        },
      ],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
  });

  function setup(request: RoleRequest | null): void {
    fixture = TestBed.createComponent(RoleRequestPage);
    root = fixture.nativeElement;

    fixture.detectChanges();

    const req = http.expectOne(`${URL}/me`);

    expect(req.request.method).toBe('GET');
    expect(req.request.headers.get('Authorization'))
      .toBe('Bearer test-jwt');

    req.flush(request, {
      status: 200,
      statusText: 'OK',
    });

    fixture.detectChanges();
  }

  function button(label: string): HTMLButtonElement | undefined {
    return Array.from(
      root.querySelectorAll('button'),
    ).find((b) => b.textContent?.trim() === label);
  }

  it('submits a request and prevents duplicate submissions', () => {
    setup(null);

    expect(button('Podnesi zahtev')).toBeDefined();

    button('Podnesi zahtev')!.click();
    fixture.detectChanges();

    const req = http.expectOne(URL);

    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({});
    expect(req.request.headers.get('Authorization'))
      .toBe('Bearer test-jwt');

    expect(button('Slanje...')?.disabled).toBeTrue();

    button('Slanje...')!.click();

    http.expectNone(URL);

    req.flush(pending, {
      status: 201,
      statusText: 'Created',
    });

    fixture.detectChanges();

    expect(root.textContent).toContain('Na čekanju');
    expect(button('Podnesi zahtev')).toBeUndefined();
  });

  it('does not allow submission when a request is pending', () => {
    setup(pending);

    expect(root.textContent).toContain('Na čekanju');
    expect(button('Podnesi zahtev')).toBeUndefined();

    http.expectNone(URL);
  });

  it('displays rejection reason and allows resubmission', () => {
    setup({
      ...pending,
      status: 'rejected',
      reject_reason: 'Nedovoljno iskustva.',
    });

    expect(root.textContent).toContain('Odbijen');
    expect(root.textContent)
      .toContain('Nedovoljno iskustva.');

    button('Podnesi novi zahtev')!.click();

    http.expectOne(URL).flush({
      ...pending,
      id: 2,
    });

    fixture.detectChanges();

    expect(root.textContent).toContain('Na čekanju');
    expect(button('Podnesi novi zahtev')).toBeUndefined();
  });

  it('does not allow authors to submit new requests', () => {
    role = 'author';

    setup(null);

    expect(root.textContent)
      .toContain('Već imate ulogu autora.');

    expect(button('Podnesi zahtev')).toBeUndefined();
  });

  it('displays approved status and refreshes user information', () => {
    setup({
      ...pending,
      status: 'approved',
    });

    expect(root.textContent).toContain('Odobren');
    expect(restoreSession).toHaveBeenCalledTimes(1);
    expect(button('Podnesi zahtev')).toBeUndefined();
  });

  it('handles loading errors and allows retry', () => {
    fixture = TestBed.createComponent(RoleRequestPage);
    root = fixture.nativeElement;
    fixture.detectChanges();

    http.expectOne(`${URL}/me`).flush(
      { error: 'Test greška' },
      {
        status: 500,
        statusText: 'Internal Server Error',
      },
    );

    fixture.detectChanges();

    expect(root.textContent).toContain('Test greška');
    expect(button('Podnesi zahtev')).toBeUndefined();

    button('Osveži status')!.click();

    http.expectOne(`${URL}/me`).flush(null, {
      status: 200,
      statusText: 'OK',
    });

    fixture.detectChanges();

    expect(button('Podnesi zahtev')).toBeDefined();
  });
});