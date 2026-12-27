import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { Location, LocationInput } from './location.model';

export interface FollowStatus {
  following: boolean;
}

@Injectable({ providedIn: 'root' })
export class LocationService {
  private readonly http = inject(HttpClient);
  private readonly api = `${environment.apiUrl}/locations`;

  list(): Observable<Location[]> {
    return this.http.get<Location[]>(this.api);
  }

  favorites(): Observable<Location[]> {
    return this.http.get<Location[]>(`${environment.apiUrl}/favorites`);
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

  uploadImage(id: number, file: File): Observable<Location> {
    const body = new FormData();
    body.append('image', file);
    return this.http.put<Location>(`${this.api}/${id}/image`, body);
  }

  setRating(id: number, value: number): Observable<Location> {
    return this.http.put<Location>(`${this.api}/${id}/rating`, { value });
  }

  removeRating(id: number): Observable<Location> {
    return this.http.delete<Location>(`${this.api}/${id}/rating`);
  }

  addFavorite(id: number): Observable<Location> {
    return this.http.put<Location>(`${this.api}/${id}/favorite`, {});
  }

  removeFavorite(id: number): Observable<Location> {
    return this.http.delete<Location>(`${this.api}/${id}/favorite`);
  }
    getFollowStatus(id: number): Observable<FollowStatus> {
    return this.http.get<FollowStatus>(
      `${this.api}/${id}/follow`
    );
  }

  followLocation(id: number): Observable<FollowStatus> {
    return this.http.put<FollowStatus>(
      `${this.api}/${id}/follow`,
      {}
    );
  }

  unfollowLocation(id: number): Observable<FollowStatus> {
    return this.http.delete<FollowStatus>(
      `${this.api}/${id}/follow`
    );
  }
}