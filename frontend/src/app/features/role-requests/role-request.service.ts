import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { RoleRequest } from './role-request.model';

@Injectable({ providedIn: 'root' })
export class RoleRequestService {
  private readonly http = inject(HttpClient);
  private readonly api = `${environment.apiUrl}/role-requests`;

  submit(): Observable<RoleRequest> {
    return this.http.post<RoleRequest>(this.api, {});
  }

  getMine(): Observable<RoleRequest | null> {
    return this.http.get<RoleRequest | null>(`${this.api}/me`);
  }
}