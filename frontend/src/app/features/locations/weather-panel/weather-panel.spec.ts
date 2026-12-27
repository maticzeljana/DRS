import { TestBed } from '@angular/core/testing';
import {
  HttpErrorResponse,
  provideHttpClient,
} from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';

import { environment } from '../../../../environments/environment';
import { WeatherService } from './weather.service';
import { WeatherForecast } from './weather.model';

describe('WeatherService', () => {
  let service: WeatherService;
  let httpMock: HttpTestingController;

  const locationId = 10;
  const url = `${environment.apiUrl}/locations/${locationId}/weather`;

  const forecast: WeatherForecast = {
    location_id: 10,
    location_name: 'Dunav',
    latitude: 45.25,
    longitude: 19.83,
    available: true,
    stale: false,
    message: null,
    fetched_at: '2026-06-15T10:00:00+00:00',
    source: 'Open-Meteo',
    units: {
      temperature: '°C',
      wind_speed: 'km/h',
      wind_direction: '°',
      pressure: 'hPa',
    },
    days: [
      {
        date: '2026-06-15',
        temperature: {
          min: 12,
          max: 26,
          avg: 19,
        },
        wind: {
          speed_avg: 8,
          speed_max: 15,
          direction_deg: 90,
          direction_label: 'E',
        },
        pressure: {
          avg: 1015,
          min: 1012,
          max: 1018,
          change: 2,
        },
        score: 85,
        category: 'povoljni',
        category_label: 'Povoljni uslovi',
        recommendation: 'Odlični uslovi za ribolov.',
        components: {
          temperature: 90,
          wind: 80,
          pressure: 85,
        },
      },
    ],
  };

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        WeatherService,
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });

    service = TestBed.inject(WeatherService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should create the service', () => {
    expect(service).toBeTruthy();
  });

  it('should retrieve forecast using GET', () => {
    service.getForecast(locationId).subscribe((response) => {
      expect(response).toEqual(forecast);
    });

    const req = httpMock.expectOne(url);

    expect(req.request.method).toBe('GET');
    expect(req.request.body).toBeNull();

    req.flush(forecast);
  });

  it('should use the correct location ID', () => {
    service.getForecast(42).subscribe();

    const req = httpMock.expectOne(
      `${environment.apiUrl}/locations/42/weather`
    );

    expect(req.request.method).toBe('GET');

    req.flush({ ...forecast, location_id: 42 });
  });

  it('should preserve weather measurement units', () => {
    service.getForecast(locationId).subscribe((response) => {
      expect(response.units.temperature).toBe('°C');
      expect(response.units.wind_speed).toBe('km/h');
      expect(response.units.wind_direction).toBe('°');
      expect(response.units.pressure).toBe('hPa');
    });

    httpMock.expectOne(url).flush(forecast);
  });

  it('should preserve fishing scores and recommendations', () => {
    service.getForecast(locationId).subscribe((response) => {
      const day = response.days[0];

      expect(day.score).toBe(85);
      expect(day.category).toBe('povoljni');
      expect(day.category_label).toBe('Povoljni uslovi');
      expect(day.recommendation).toBe(
        'Odlični uslovi za ribolov.'
      );
    });

    httpMock.expectOne(url).flush(forecast);
  });

  it('should preserve stale forecast data', () => {
    const staleForecast: WeatherForecast = {
      ...forecast,
      stale: true,
      message: 'Prikazana je poslednja uspešna prognoza.',
    };

    service.getForecast(locationId).subscribe((response) => {
      expect(response.stale).toBeTrue();
      expect(response.available).toBeTrue();
      expect(response.days.length).toBe(1);
      expect(response.message).toBe(staleForecast.message);
    });

    httpMock.expectOne(url).flush(staleForecast);
  });

  it('should preserve unavailable forecast response', () => {
    const unavailable: WeatherForecast = {
      ...forecast,
      available: false,
      stale: false,
      message: 'Prognoza trenutno nije dostupna.',
      fetched_at: null,
      days: [],
    };

    service.getForecast(locationId).subscribe((response) => {
      expect(response.available).toBeFalse();
      expect(response.days.length).toBe(0);
      expect(response.fetched_at).toBeNull();
      expect(response.message).toBe(unavailable.message);
    });

    httpMock.expectOne(url).flush(unavailable);
  });

  it('should handle multiple independent location requests', () => {
    service.getForecast(1).subscribe((response) => {
      expect(response.location_id).toBe(1);
    });

    service.getForecast(2).subscribe((response) => {
      expect(response.location_id).toBe(2);
    });

    const first = httpMock.expectOne(
      `${environment.apiUrl}/locations/1/weather`
    );

    const second = httpMock.expectOne(
      `${environment.apiUrl}/locations/2/weather`
    );

    second.flush({ ...forecast, location_id: 2 });
    first.flush({ ...forecast, location_id: 1 });
  });

  it('should allow repeated forecast requests', () => {
    service.getForecast(locationId).subscribe();
    httpMock.expectOne(url).flush(forecast);

    service.getForecast(locationId).subscribe();
    httpMock.expectOne(url).flush(forecast);
  });

  it('should cancel an unfinished HTTP request on unsubscribe', () => {
    const subscription = service.getForecast(locationId).subscribe();

    const req = httpMock.expectOne(url);

    subscription.unsubscribe();

    expect(req.cancelled).toBeTrue();
  });

  const errors = [
    { status: 400, statusText: 'Bad Request' },
    { status: 401, statusText: 'Unauthorized' },
    { status: 403, statusText: 'Forbidden' },
    { status: 404, statusText: 'Not Found' },
    { status: 429, statusText: 'Too Many Requests' },
    { status: 500, statusText: 'Internal Server Error' },
    { status: 502, statusText: 'Bad Gateway' },
    { status: 503, statusText: 'Service Unavailable' },
    { status: 504, statusText: 'Gateway Timeout' },
  ];

  for (const error of errors) {
    it(`should propagate HTTP ${error.status}`, () => {
      const errorSpy = jasmine.createSpy('error');

      service.getForecast(locationId).subscribe({
        next: () => fail('Expected an HTTP error'),
        error: errorSpy,
      });

      const req = httpMock.expectOne(url);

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

  it('should propagate network errors', () => {
    const errorSpy = jasmine.createSpy('error');

    service.getForecast(locationId).subscribe({
      next: () => fail('Expected a network error'),
      error: errorSpy,
    });

    const req = httpMock.expectOne(url);

    req.error(new ProgressEvent('error'));

    expect(errorSpy).toHaveBeenCalledTimes(1);

    const receivedError: HttpErrorResponse =
      errorSpy.calls.mostRecent().args[0];

    expect(receivedError.status).toBe(0);
  });
});