import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { PopularLocation, TopAuthor } from './ranking.model';

@Injectable({ providedIn: 'root' })
export class RankingService {
  private readonly http = inject(HttpClient);

  popularLocations(): Observable<PopularLocation[]> {
    return this.http.get<PopularLocation[]>(`${environment.apiUrl}/locations/popular`);
  }

  topAuthors(): Observable<TopAuthor[]> {
    return this.http.get<TopAuthor[]>(`${environment.apiUrl}/authors/top`);
  }
}
