import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';

import { environment } from '../../../environments/environment';
import { AuthorProfileData } from './author.model';

@Injectable({ providedIn: 'root' })
export class AuthorService {
  private readonly http = inject(HttpClient);

  get(id: number) {
    return this.http.get<AuthorProfileData>(`${environment.apiUrl}/authors/${id}`);
  }
}
