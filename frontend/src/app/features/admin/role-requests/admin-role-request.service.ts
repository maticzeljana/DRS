import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../../environments/environment';
import { RoleRequest } from '../../role-requests/role-request.model';
import { AdminRoleRequest } from './admin-role-request.model';

@Injectable({ providedIn: 'root' })
export class AdminRoleRequestService {
  private readonly http = inject(HttpClient);
  private readonly api = `${environment.apiUrl}/admin/role-requests`;

  list(): Observable<AdminRoleRequest[]> {
    return this.http.get<AdminRoleRequest[]>(this.api);
  }

  approve(requestId: number): Observable<RoleRequest> {
    return this.http.post<RoleRequest>(
      `${this.api}/${requestId}/approve`,
      {},
    );
  }

  reject(
    requestId: number,
    rejectReason: string,
  ): Observable<RoleRequest> {
    return this.http.post<RoleRequest>(
      `${this.api}/${requestId}/reject`,
      { reject_reason: rejectReason },
    );
  }
}