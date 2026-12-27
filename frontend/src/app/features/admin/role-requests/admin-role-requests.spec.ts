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
import { AdminRoleRequest } from '../admin-role-request.model';
import { AdminRoleRequests } from './admin-role-requests';
import { RealtimeService } from '../../../core/realtime.service';
import { Subject } from 'rxjs';const URL = `${environment.apiUrl}/admin/role-requests`;

const pending: AdminRoleRequest = {
  id: 1,
  user_id: 7,
  first_name: 'Ana',
  last_name: 'Anić',
  email: 'ana@example.com',
  status: 'pending',
  reject_reason: null,
  created_at: '2026-12-19T18:00:00Z',
};

describe('AdminRoleRequests', () => {
  let fixture: ComponentFixture<AdminRoleRequests>;
  let http: HttpTestingController;
  let root: HTMLElement;
    let newRoleRequest$: Subject<void>;
  let connected$: Subject<void>;

  function receive(event: string): void {
    if (event === 'role_request:new') {
      newRoleRequest$.next();
    } else if (event === 'connect') {
      connected$.next();
    }
  }

  beforeEach(async () => {
     newRoleRequest$ = new Subject<void>();
    connected$ = new Subject<void>();
    await TestBed.configureTestingModule({
      imports: [AdminRoleRequests],
      providers: [
        provideRouter([]),
        {
            provide: RealtimeService,
            useValue: {
            newRoleRequest$: newRoleRequest$.asObservable(),
            connected$: connected$.asObservable(),
          },
        },        provideHttpClient(
          withInterceptors([authInterceptor]),
        ),
        provideHttpClientTesting(),
        {
          provide: AuthService,
          useValue: {
            token: () => 'admin-jwt',
            clearSession: jasmine.createSpy('clearSession'),
          },
        },
      ],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);

    fixture = TestBed.createComponent(AdminRoleRequests);
    root = fixture.nativeElement;

    fixture.detectChanges();
  });

  afterEach(() => {
    http.verify();
  });

  function load(requests: AdminRoleRequest[]): void {
    const req = http.expectOne(URL);

    expect(req.request.method).toBe('GET');
    expect(req.request.headers.get('Authorization'))
      .toBe('Bearer admin-jwt');

    req.flush(requests);

    fixture.detectChanges();
  }

  function button(label: string): HTMLButtonElement | undefined {
    return Array.from(
      root.querySelectorAll('button'),
    ).find((b) => b.textContent?.trim() === label);
  }

  function enterReason(value: string): void {
    const textarea = root.querySelector(
      'textarea',
    ) as HTMLTextAreaElement;

    textarea.value = value;
    textarea.dispatchEvent(new Event('input'));

    fixture.detectChanges();
  }

  it('displays pending requests with requester information', () => {
    load([pending]);

    expect(root.textContent).toContain('Ana Anić');
    expect(root.textContent).toContain('ana@example.com');
    expect(root.textContent).toContain('Na čekanju');

    expect(root.querySelectorAll('.request-card').length)
      .toBe(1);
  });

  it('approves a request and removes it from the list', () => {
    load([
      pending,
      {
        ...pending,
        id: 2,
        user_id: 8,
        first_name: 'Marko',
        last_name: 'Marković',
        email: 'marko@example.com',
      },
    ]);

    spyOn(window, 'confirm').and.returnValue(true);

    button('Odobri')!.click();
    fixture.detectChanges();

    const req = http.expectOne(`${URL}/1/approve`);

    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({});
    expect(req.request.headers.get('Authorization'))
      .toBe('Bearer admin-jwt');

    req.flush({
      ...pending,
      status: 'approved',
    });

    fixture.detectChanges();

    expect(root.textContent)
      .toContain('Zahtev je uspešno odobren.');

    expect(root.textContent).not.toContain('Ana Anić');
    expect(root.textContent).toContain('Marko Marković');

    expect(root.querySelectorAll('.request-card').length)
      .toBe(1);
  });

  it('requires a rejection reason and submits trimmed input', () => {
    load([pending]);

    button('Odbij')!.click();
    fixture.detectChanges();

    expect(button('Potvrdi odbijanje')?.disabled)
      .toBeTrue();

    enterReason('   ');

    expect(button('Potvrdi odbijanje')?.disabled)
      .toBeTrue();

    http.expectNone(`${URL}/1/reject`);

    enterReason('  Nedovoljno iskustva.  ');

    expect(button('Potvrdi odbijanje')?.disabled)
      .toBeFalse();

    button('Potvrdi odbijanje')!.click();

    const req = http.expectOne(`${URL}/1/reject`);

    expect(req.request.method).toBe('POST');
    expect(req.request.headers.get('Authorization'))
      .toBe('Bearer admin-jwt');

    expect(req.request.body).toEqual({
      reject_reason: 'Nedovoljno iskustva.',
    });

    req.flush({
      ...pending,
      status: 'rejected',
      reject_reason: 'Nedovoljno iskustva.',
    });

    fixture.detectChanges();

    expect(root.textContent)
      .toContain('Zahtev je uspešno odbijen.');

    expect(root.querySelectorAll('.request-card').length)
      .toBe(0);
  });

  it('cancels rejection without contacting the backend', () => {
    load([pending]);

    button('Odbij')!.click();
    fixture.detectChanges();

    enterReason('Test reason');

    button('Otkaži')!.click();
    fixture.detectChanges();

    http.expectNone(`${URL}/1/reject`);

    expect(root.querySelector('textarea')).toBeNull();
    expect(button('Odbij')).toBeDefined();
  });

  it('displays a conflict error without removing the request', () => {
    load([pending]);

    spyOn(window, 'confirm').and.returnValue(true);

    button('Odobri')!.click();

    http.expectOne(`${URL}/1/approve`).flush(
      { error: 'Zahtev je već obrađen.' },
      {
        status: 409,
        statusText: 'Conflict',
      },
    );

    fixture.detectChanges();

    expect(root.textContent)
      .toContain('Zahtev je već obrađen.');

    expect(root.querySelectorAll('.request-card').length)
      .toBe(1);
  });

  it('displays an empty state when no requests exist', () => {
    load([]);

    expect(root.textContent)
      .toContain('Trenutno nema zahteva na čekanju.');

    expect(root.querySelectorAll('.request-card').length)
      .toBe(0);
  });

  it('handles loading errors and refreshes the list', () => {
    http.expectOne(URL).flush(
      { error: 'Test greška' },
      {
        status: 500,
        statusText: 'Internal Server Error',
      },
    );

    fixture.detectChanges();

    expect(root.textContent).toContain('Test greška');

    button('Osveži')!.click();

    http.expectOne(URL).flush([pending]);

    fixture.detectChanges();

    expect(root.textContent).toContain('Ana Anić');
    expect(root.textContent).not.toContain('Test greška');
  });
    it('updates on new requests and reconnect without losing a draft', () => {
    load([pending]);

    button('Odbij')!.click();
    fixture.detectChanges();

    enterReason('Draft');

    const rows = [
      pending,
      { ...pending, id: 2, user_id: 8 },
    ];

    for (const event of ['role_request:new', 'connect']) {
      receive(event);
      load(rows);

      expect(root.querySelectorAll('.request-card').length).toBe(2);
      expect(root.querySelector('textarea')?.value).toBe('Draft');
    }

    expect(newRoleRequest$.observed).toBeTrue();
    expect(connected$.observed).toBeTrue();

    fixture.destroy();

    expect(newRoleRequest$.observed).toBeFalse();
    expect(connected$.observed).toBeFalse();
  });

  it('catches up after a notification during initial loading', () => {
    receive('role_request:new');

    load([]);
    load([pending]);

    expect(root.textContent).toContain('Ana Anić');
  });
});