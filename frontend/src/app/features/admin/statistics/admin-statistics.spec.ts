import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { environment } from '../../../../environments/environment';
import { AdminStatistics } from './admin-statistics';

const URL_STATS = `${environment.apiUrl}/admin/statistics`;

describe('AdminStatistics', () => {
  let fixture: ComponentFixture<AdminStatistics>;
  let http: HttpTestingController;
  let root: HTMLElement;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AdminStatistics],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function open() {
    fixture = TestBed.createComponent(AdminStatistics);
    root = fixture.nativeElement;
    fixture.detectChanges();
  }

  function answer(users: number) {
    http.expectOne(URL_STATS).flush({ users, authors: 4, anglers: 8, locations: 9 });
    fixture.detectChanges();
  }

  function refresh() {
    root.querySelector('button')!.click();
    fixture.detectChanges();
  }

  const values = () => Array.from(root.querySelectorAll('.stat strong'), el => el.textContent);

  it('shows all numbers and reloads them on refresh', () => {
    open();
    answer(12);
    expect(values()).toEqual(['12', '4', '8', '9']);

    refresh();
    answer(13);
    expect(values()[0]).toBe('13');
  });

  it('shows an error and allows retry', () => {
    open();
    http.expectOne(URL_STATS).flush(
      { error: 'Greška na serveru.' },
      { status: 500, statusText: 'Server Error' },
    );
    fixture.detectChanges();
    expect(root.querySelector('[role="alert"]')!.textContent).toContain('Greška na serveru.');

    refresh();
    answer(12);
    expect(root.querySelector('[role="alert"]')).toBeNull();
    expect(values().length).toBe(4);
  });
});
