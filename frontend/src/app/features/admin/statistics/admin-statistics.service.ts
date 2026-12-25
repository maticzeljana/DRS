import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { environment } from '../../../../environments/environment';

export interface AdminStats {
  users: number;
  authors: number;
  anglers: number;
  locations: number;
}

@Injectable({ providedIn: 'root' })
export class AdminStatisticsService {
  private readonly http = inject(HttpClient);

  get() {
    return this.http.get<AdminStats>(`${environment.apiUrl}/admin/statistics`);
  }
}
