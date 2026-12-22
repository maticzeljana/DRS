import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { environment } from '../../../../environments/environment';
import { AuthService } from '../../../core/auth.service';
import { AdminUsers } from './admin-users';

describe('AdminUsers', () => {
  const url = `${environment.apiUrl}/admin/users`;
  let fixture: ComponentFixture<AdminUsers>;
  let http: HttpTestingController;
  let root: HTMLElement;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [AdminUsers],
      providers: [
        provideRouter([]), provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { currentUser: () => ({ id: 3 }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(AdminUsers);
    root = fixture.nativeElement;
    fixture.detectChanges();
    http.expectOne({ method: 'GET', url }).flush([
      { id: 3, first_name: 'Ana', last_name: 'A', email: 'a@example.com', role: 'admin' },
      { id: 4, first_name: 'Mira', last_name: 'B', email: 'b@example.com', role: 'author' },
    ]);
    fixture.detectChanges();
  });

  afterEach(() => http.verify());

  it('protects the current account and respects cancellation', () => {
    expect(root.textContent).toContain('Vaš nalog');
    expect(root.textContent).toContain('Autor');
    expect(root.querySelectorAll('.remove').length).toBe(1);
    spyOn(window, 'confirm').and.returnValue(false);
    root.querySelector<HTMLButtonElement>('.remove')!.click();
    http.expectNone(req => req.method === 'DELETE');
  });

  it('sends one delete and removes only the confirmed account', () => {
    spyOn(window, 'confirm').and.returnValue(true);
    const button = root.querySelector<HTMLButtonElement>('.remove')!;
    button.click();
    button.click();
    http.expectOne({ method: 'DELETE', url: url + '/4' })
      .flush(null, { status: 204, statusText: 'No Content' });
    fixture.detectChanges();
    expect(root.querySelectorAll('article').length).toBe(1);
    expect(root.querySelector('article')?.textContent).toContain('Ana');
  });

  it('keeps the row on failure and displays the error', () => {
    spyOn(window, 'confirm').and.returnValue(true);
    root.querySelector<HTMLButtonElement>('.remove')!.click();
    http.expectOne(url + '/4').flush({ error: 'Greška' }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    expect(root.querySelectorAll('article').length).toBe(2);
    expect(root.querySelector('[role=alert]')?.textContent).toContain('Greška');
  });
});