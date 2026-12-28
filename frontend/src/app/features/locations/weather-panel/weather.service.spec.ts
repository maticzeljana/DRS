import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../../../environments/environment';
import { WeatherService } from './weather.service';
import { WeatherForecast } from './weather.model';

describe('WeatherService', () => {
  let service: WeatherService;
  let http: HttpTestingController;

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
    days: [],
  };

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        WeatherService,
      ],
    });

    service = TestBed.inject(WeatherService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
  });

  it('should create the service', () => {
    expect(service).toBeTruthy();
  });

  it('should send a GET request to the weather endpoint', () => {
    service.getForecast(10).subscribe();

    const req = http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    );

    expect(req.request.method).toBe('GET');

    req.flush(forecast);
  });

  it('should return the forecast unchanged', () => {
    service.getForecast(10).subscribe((response) => {
      expect(response).toEqual(forecast);
    });

    http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    ).flush(forecast);
  });

  it('should use the supplied location ID', () => {
    service.getForecast(42).subscribe();

    const req = http.expectOne(
      `${environment.apiUrl}/locations/42/weather`
    );

    req.flush({ ...forecast, location_id: 42 });
  });

  it('should not send a request body', () => {
    service.getForecast(10).subscribe();

    const req = http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    );

    expect(req.request.body).toBeNull();

    req.flush(forecast);
  });

  it('should preserve stale forecast information', () => {
    const staleForecast = {
      ...forecast,
      stale: true,
      message: 'Prikazani su prethodno sačuvani podaci.',
    };

    service.getForecast(10).subscribe((response) => {
      expect(response.stale).toBeTrue();
      expect(response.message).toBe(staleForecast.message);
    });

    http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    ).flush(staleForecast);
  });

  it('should preserve unavailable forecast information', () => {
    const unavailableForecast = {
      ...forecast,
      available: false,
      fetched_at: null,
      message: 'Prognoza trenutno nije dostupna.',
    };

    service.getForecast(10).subscribe((response) => {
      expect(response.available).toBeFalse();
      expect(response.days).toEqual([]);
      expect(response.message).toBe(unavailableForecast.message);
    });

    http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    ).flush(unavailableForecast);
  });

  it('should propagate 404 errors', () => {
    service.getForecast(999).subscribe({
      next: () => fail('Expected a 404 error'),
      error: (error) => {
        expect(error.status).toBe(404);
      },
    });

    http.expectOne(
      `${environment.apiUrl}/locations/999/weather`
    ).flush(
      { message: 'Location not found' },
      { status: 404, statusText: 'Not Found' }
    );
  });

  it('should propagate 500 errors', () => {
    service.getForecast(10).subscribe({
      next: () => fail('Expected a 500 error'),
      error: (error) => {
        expect(error.status).toBe(500);
      },
    });

    http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    ).flush(
      { message: 'Internal server error' },
      { status: 500, statusText: 'Internal Server Error' }
    );
  });

  it('should propagate network errors', () => {
    service.getForecast(10).subscribe({
      next: () => fail('Expected a network error'),
      error: (error) => {
        expect(error.status).toBe(0);
      },
    });

    http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    ).error(new ProgressEvent('error'));
  });

  it('should handle requests for different locations independently', () => {
    service.getForecast(10).subscribe((response) => {
      expect(response.location_id).toBe(10);
    });

    service.getForecast(20).subscribe((response) => {
      expect(response.location_id).toBe(20);
    });

    const first = http.expectOne(
      `${environment.apiUrl}/locations/10/weather`
    );

    const second = http.expectOne(
      `${environment.apiUrl}/locations/20/weather`
    );

    second.flush({ ...forecast, location_id: 20 });
    first.flush(forecast);
  });
});