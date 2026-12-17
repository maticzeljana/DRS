import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { environment } from '../../../environments/environment';
import { authInterceptor } from '../../core/auth.interceptor';
import { CommentService } from '../comments/comment.service';
import { CatchInput } from './catch.model';
import { CatchService } from './catch.service';

const API = environment.apiUrl;
const DATA: CatchInput = { species: 'šaran', weight_kg: 4.2, length_cm: 60, caught_on: '2026-11-01' };

/** Slanje slike ide kao multipart/form-data; Željanin authInterceptor mora i tada da doda token. */
describe('CatchService i CommentService (slike, multipart)', () => {
  let catches: CatchService;
  let comments: CommentService;
  let http: HttpTestingController;
  const image = new File(['slika'], 'riba.png', { type: 'image/png' });

  beforeEach(() => {
    localStorage.setItem('token', 'jwt-token');
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    catches = TestBed.inject(CatchService);
    comments = TestBed.inject(CommentService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem('token');
  });

  it('unos ulova sa slikom šalje FormData sa poljima i slikom, uz token', () => {
    catches.create(1, DATA, image).subscribe();
    const req = http.expectOne(`${API}/locations/1/catches`);
    expect(req.request.method).toBe('POST');
    expect(req.request.headers.get('Authorization')).toBe('Bearer jwt-token');
    const body = req.request.body as FormData;
    expect(body instanceof FormData).toBeTrue();
    expect(body.get('species')).toBe('šaran');
    expect(body.get('weight_kg')).toBe('4.2');
    expect(body.get('image')).toBe(image);
    req.flush({});
  });

  it('izmena ulova (PUT) sa slikom nosi token', () => {
    catches.update(7, DATA, image).subscribe();
    const req = http.expectOne(`${API}/catches/7`);
    expect(req.request.method).toBe('PUT');
    expect(req.request.headers.get('Authorization')).toBe('Bearer jwt-token');
    expect((req.request.body as FormData).get('image')).toBe(image);
    req.flush({});
  });

  it('ulov bez slike ne šalje polje image', () => {
    catches.create(1, DATA).subscribe();
    const req = http.expectOne(`${API}/locations/1/catches`);
    expect((req.request.body as FormData).has('image')).toBeFalse();
    req.flush({});
  });

  it('komentar sa slikom šalje FormData uz token', () => {
    comments.create(1, { title: 'Naslov', text: 'Tekst' }, image).subscribe();
    const req = http.expectOne(`${API}/locations/1/comments`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer jwt-token');
    const body = req.request.body as FormData;
    expect(body.get('title')).toBe('Naslov');
    expect(body.get('image')).toBe(image);
    req.flush({});
  });
});
