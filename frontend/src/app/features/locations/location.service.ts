import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { Location } from './location.model';

@Injectable({ providedIn: 'root' })
export class LocationService {
  private readonly http = inject(HttpClient);
  private readonly api = `${environment.apiUrl}/locations`;

  list(): Observable<Location[]> {
    return this.http.get<Location[]>(this.api);
  }

  get(id: number): Observable<Location> {
    return this.http.get<Location>(`${this.api}/${id}`);
  }
}