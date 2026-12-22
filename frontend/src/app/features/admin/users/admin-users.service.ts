import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { environment } from '../../../../environments/environment';
import { User } from '../../../core/models/user.model';

export type AdminUser = Pick<User, 'id' | 'first_name' | 'last_name' | 'email' | 'role'>;

@Injectable({ providedIn: 'root' })
export class AdminUsersService {
  private readonly http = inject(HttpClient);
  private readonly url = `${environment.apiUrl}/admin/users`;

  list() {
    return this.http.get<AdminUser[]>(this.url);
  }

  remove(id: number) {
    return this.http.delete<void>(`${this.url}/${id}`);
  }
}