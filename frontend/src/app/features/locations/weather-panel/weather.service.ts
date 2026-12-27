import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../../environments/environment';
import { WeatherForecast } from './weather.model';

@Injectable({
  providedIn: 'root',
})
export class WeatherService {
  private readonly http = inject(HttpClient);

  getForecast(locationId: number): Observable<WeatherForecast> {
    return this.http.get<WeatherForecast>(
      `${environment.apiUrl}/locations/${locationId}/weather`
    );
  }
}