import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { Catch, CatchInput, LocationCatches } from './catch.model';

@Injectable({ providedIn: 'root' })
export class CatchService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  listForLocation(locationId: number): Observable<LocationCatches> {
    return this.http.get<LocationCatches>(`${this.api}/locations/${locationId}/catches`);
  }

  mine(): Observable<Catch[]> {
    return this.http.get<Catch[]>(`${this.api}/catches/mine`);
  }

  get(id: number): Observable<Catch> {
    return this.http.get<Catch>(`${this.api}/catches/${id}`);
  }

  create(locationId: number, data: CatchInput, image?: File | null): Observable<Catch> {
    return this.http.post<Catch>(`${this.api}/locations/${locationId}/catches`, this.toFormData(data, image));
  }

  update(id: number, data: CatchInput, image?: File | null): Observable<Catch> {
    return this.http.put<Catch>(`${this.api}/catches/${id}`, this.toFormData(data, image));
  }

  /** Polja + opciona slika kao multipart/form-data (backend čita sliku iz polja 'image'). */
  private toFormData(data: CatchInput, image?: File | null): FormData {
    const fd = new FormData();
    Object.entries(data).forEach(([key, value]) => fd.append(key, String(value)));
    if (image) fd.append('image', image);
    return fd;
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.api}/catches/${id}`);
  }
}
