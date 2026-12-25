import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { environment } from '../../../../environments/environment';
import { AuthorProfileData } from '../author.model';
import { AuthorProfile } from './author-profile';

const URL_AUTHOR = `${environment.apiUrl}/authors/5`;

const AUTHOR: AuthorProfileData = {
  id: 5, first_name: 'Ana', last_name: 'Anić', country: 'Srbija', image_url: null,
  joined_at: '2026-03-15T10:00:00+00:00', locations_count: 0, average_rating: null,
  biggest_catch: null, locations: [],
};

describe('AuthorProfile', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AuthorProfile],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ id: '5' })) } },
      ],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function render(answer: (request: ReturnType<HttpTestingController['expectOne']>) => void) {
    const fixture = TestBed.createComponent(AuthorProfile);
    fixture.detectChanges();
    answer(http.expectOne(URL_AUTHOR));
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  it('shows an author without ratings, catches and locations', () => {
    const root = render(r => r.flush(AUTHOR));

    expect(root.querySelector('h1')!.textContent).toContain('Ana Anić');
    expect(root.textContent).toContain('15.03.2026.');
    expect(root.textContent).toContain('Još nema ocena.');
    expect(root.textContent).toContain('Još nema ulova.');
    expect(root.textContent).toContain('Autor još nema nijednu lokaciju.');
  });

  it('shows rating and the biggest catch with a link to its location', () => {
    const root = render(r => r.flush({
      ...AUTHOR,
      average_rating: 4.5,
      biggest_catch: {
        species: 'Som', weight_kg: 32.5, length_cm: 160, caught_on: '2026-07-01',
        image_url: null, location_id: 9, location_name: 'Tisa', angler_name: 'Pera Perić',
      },
    }));

    expect(root.textContent).toContain('32.5 kg');
    expect(root.querySelector('a[href="/locations/9"]')!.textContent).toContain('Tisa');
  });

  it('shows the server error', () => {
    const root = render(r => r.flush(
      { error: 'Autor nije pronađen.' }, { status: 404, statusText: 'Not Found' },
    ));
    expect(root.querySelector('[role="alert"]')!.textContent).toContain('Autor nije pronađen.');
  });
});
