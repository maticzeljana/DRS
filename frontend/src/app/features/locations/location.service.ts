import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { Location, LocationInput } from './location.model';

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

  create(data: LocationInput): Observable<Location> {
    return this.http.post<Location>(this.api, data);
  }

  update(id: number, data: LocationInput): Observable<Location> {
    return this.http.put<Location>(`${this.api}/${id}`, data);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.api}/${id}`);
  }

  /** Slika se šalje posebno, kao polje "image" u multipart zahtevu. */
  uploadImage(id: number, file: File): Observable<Location> {
    const body = new FormData();
    body.append('image', file);
    return this.http.put<Location>(`${this.api}/${id}/image`, body);
  }

}