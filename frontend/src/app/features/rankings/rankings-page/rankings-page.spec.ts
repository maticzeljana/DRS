import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { environment } from '../../../../environments/environment';
import { RankingsPage } from './rankings-page';

const LOCATIONS_URL = `${environment.apiUrl}/locations/popular`;
const AUTHORS_URL = `${environment.apiUrl}/authors/top`;

describe('RankingsPage', () => {
  let fixture: ComponentFixture<RankingsPage>;
  let http: HttpTestingController;
  let root: HTMLElement;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [RankingsPage],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(RankingsPage);
    root = fixture.nativeElement;
    fixture.detectChanges();
  });

  afterEach(() => http.verify());

  it('shows popular locations and top authors', () => {
    http.expectOne(LOCATIONS_URL).flush([
      {
        id: 1, name: 'Tisa', water_type: 'reka', image_url: null, author_id: 2,
        author_name: 'Ana Anić', average_rating: 4.5, ratings_count: 2, favorites_count: 3,
      },
    ]);
    http.expectOne(AUTHORS_URL).flush([
      { author_id: 2, first_name: 'Ana', last_name: 'Anić', average_rating: 4.5, rated_locations: 1 },
    ]);
    fixture.detectChanges();

    expect(root.textContent).toContain('Tisa');
    expect(root.textContent).toContain('★ 4.5 (2)');
    expect(root.querySelector('.location-card .author a')?.getAttribute('href')).toBe('/authors/2');
    expect(root.querySelector('.location-card h3 a')?.getAttribute('href')).toBe('/locations/1');
    const row = root.querySelector('.author-row')!;
    expect(row.textContent).toContain('★ 4.50');
    expect(row.querySelector('a')!.getAttribute('href')).toBe('/authors/2');
  });

  it('keeps one list when the other fails', () => {
    http.expectOne(LOCATIONS_URL).flush({}, { status: 500, statusText: 'Error' });
    http.expectOne(AUTHORS_URL).flush([]);
    fixture.detectChanges();

    expect(root.querySelector('[role="alert"]')).not.toBeNull();
    expect(root.textContent).toContain('Još nema ocenjenih autora.');
  });
});
