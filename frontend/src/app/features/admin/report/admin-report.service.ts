import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { environment } from '../../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class AdminReportService {
  private readonly http = inject(HttpClient);

  generate() {
    return this.http.get(`${environment.apiUrl}/admin/report`, { responseType: 'blob' });
  }
}
