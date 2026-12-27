import { TestBed } from '@angular/core/testing';
import {
  HttpErrorResponse,
  provideHttpClient,
} from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';

import { environment } from '../../../environments/environment';
import { LocationService } from './location.service';

describe('LocationService - Following', () => {
  let service: LocationService;
  let httpMock: HttpTestingController;

  const locationId = 10;
  const url = `${environment.apiUrl}/locations/${locationId}/follow`;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        LocationService,
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });

    service = TestBed.inject(LocationService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should create the service', () => {
    expect(service).toBeTruthy();
  });

  it('should retrieve following status using GET', () => {
    service.getFollowStatus(locationId).subscribe((response) => {
      expect(response.following).toBeTrue();
    });

    const req = httpMock.expectOne(url);

    expect(req.request.method).toBe('GET');
    expect(req.request.body).toBeNull();

    req.flush({ following: true });
  });

  it('should retrieve false when not following', () => {
    service.getFollowStatus(locationId).subscribe((response) => {
      expect(response.following).toBeFalse();
    });

    const req = httpMock.expectOne(url);

    expect(req.request.method).toBe('GET');

    req.flush({ following: false });
  });

  it('should follow a location using PUT', () => {
    service.followLocation(locationId).subscribe((response) => {
      expect(response.following).toBeTrue();
    });

    const req = httpMock.expectOne(url);

    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({});

    req.flush({ following: true });
  });

  it('should unfollow a location using DELETE', () => {
    service.unfollowLocation(locationId).subscribe((response) => {
      expect(response.following).toBeFalse();
    });

    const req = httpMock.expectOne(url);

    expect(req.request.method).toBe('DELETE');
    expect(req.request.body).toBeNull();

    req.flush({ following: false });
  });

  it('should use the correct location ID in the URL', () => {
    const differentId = 42;

    service.followLocation(differentId).subscribe();

    const req = httpMock.expectOne(
      `${environment.apiUrl}/locations/42/follow`
    );

    expect(req.request.method).toBe('PUT');

    req.flush({ following: true });
  });

  it('should not send a user ID in the follow request', () => {
    service.followLocation(locationId).subscribe();

    const req = httpMock.expectOne(url);

    expect(req.request.body).toEqual({});
    expect(req.request.params.keys()).toEqual([]);

    req.flush({ following: true });
  });

  it('should handle follow and unfollow independently', () => {
    service.followLocation(locationId).subscribe((response) => {
      expect(response.following).toBeTrue();
    });

    const followRequest = httpMock.expectOne(url);

    expect(followRequest.request.method).toBe('PUT');

    followRequest.flush({ following: true });

    service.unfollowLocation(locationId).subscribe((response) => {
      expect(response.following).toBeFalse();
    });

    const unfollowRequest = httpMock.expectOne(url);

    expect(unfollowRequest.request.method).toBe('DELETE');

    unfollowRequest.flush({ following: false });
  });

  it('should support requests for multiple locations', () => {
    service.getFollowStatus(1).subscribe((response) => {
      expect(response.following).toBeTrue();
    });

    service.getFollowStatus(2).subscribe((response) => {
      expect(response.following).toBeFalse();
    });

    const first = httpMock.expectOne(
      `${environment.apiUrl}/locations/1/follow`
    );

    const second = httpMock.expectOne(
      `${environment.apiUrl}/locations/2/follow`
    );

    first.flush({ following: true });
    second.flush({ following: false });
  });

  const operations = [
    {
      name: 'getFollowStatus',
      method: 'GET',
      execute: () => service.getFollowStatus(locationId),
    },
    {
      name: 'followLocation',
      method: 'PUT',
      execute: () => service.followLocation(locationId),
    },
    {
      name: 'unfollowLocation',
      method: 'DELETE',
      execute: () => service.unfollowLocation(locationId),
    },
  ];

  const errors = [
    { status: 401, statusText: 'Unauthorized' },
    { status: 403, statusText: 'Forbidden' },
    { status: 404, statusText: 'Not Found' },
    { status: 500, statusText: 'Internal Server Error' },
  ];

  for (const operation of operations) {
    for (const error of errors) {
      it(`should propagate HTTP ${error.status} for ${operation.name}`, () => {
        const errorSpy = jasmine.createSpy('error');

        operation.execute().subscribe({
          next: () => fail('Expected an HTTP error'),
          error: errorSpy,
        });

        const req = httpMock.expectOne(url);

        expect(req.request.method).toBe(operation.method);

        req.flush(
          { message: error.statusText },
          {
            status: error.status,
            statusText: error.statusText,
          }
        );

        expect(errorSpy).toHaveBeenCalledTimes(1);

        const receivedError: HttpErrorResponse =
          errorSpy.calls.mostRecent().args[0];

        expect(receivedError.status).toBe(error.status);
      });
    }

    it(`should propagate network errors for ${operation.name}`, () => {
      const errorSpy = jasmine.createSpy('error');

      operation.execute().subscribe({
        next: () => fail('Expected a network error'),
        error: errorSpy,
      });

      const req = httpMock.expectOne(url);

      expect(req.request.method).toBe(operation.method);

      req.error(new ProgressEvent('error'));

      expect(errorSpy).toHaveBeenCalledTimes(1);

      const receivedError: HttpErrorResponse =
        errorSpy.calls.mostRecent().args[0];

      expect(receivedError.status).toBe(0);
    });
  }
});