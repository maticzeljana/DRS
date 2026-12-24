import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { environment } from '../../../../environments/environment';
import { AdminReport } from './admin-report';

const URL_REPORT = `${environment.apiUrl}/admin/report`;

describe('AdminReport', () => {
  let fixture: ComponentFixture<AdminReport>;
  let http: HttpTestingController;
  let root: HTMLElement;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AdminReport],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(AdminReport);
    root = fixture.nativeElement;
    fixture.detectChanges();
  });

  afterEach(() => http.verify());

  function click() {
    root.querySelector('button')!.click();
    fixture.detectChanges();
    return http.expectOne(URL_REPORT);
  }

  const link = () => root.querySelector<HTMLAnchorElement>('a[download]');

  it('offers the download after generating', () => {
    expect(link()).toBeNull();
    const request = click();
    expect(request.request.responseType).toBe('blob');
    expect(root.querySelector('button')!.disabled).toBeTrue();

    request.flush(new Blob(['%PDF'], { type: 'application/pdf' }));
    fixture.detectChanges();

    expect(link()!.getAttribute('download')).toBe('izvestaj.pdf');
    expect(link()!.href).toMatch(/^blob:/);
  });

  it('shows the server message when generating fails', async () => {
    click().flush(new Blob([JSON.stringify({ error: 'Izveštaj se već pravi.' })]), {
      status: 503,
      statusText: 'Service Unavailable',
    });
    // Poruka se čita iz Blob-a asinhrono.
    await new Promise(resolve => setTimeout(resolve, 50));
    fixture.detectChanges();

    expect(root.querySelector('[role="alert"]')!.textContent).toContain('Izveštaj se već pravi.');
    expect(link()).toBeNull();
  });
});
