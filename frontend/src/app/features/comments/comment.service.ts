import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { Comment, CommentInput } from './comment.model';

@Injectable({ providedIn: 'root' })
export class CommentService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  listForLocation(locationId: number): Observable<Comment[]> {
    return this.http.get<Comment[]>(`${this.api}/locations/${locationId}/comments`);
  }

  create(locationId: number, data: CommentInput, image?: File | null): Observable<Comment> {
    const fd = new FormData();
    fd.append('title', data.title);
    fd.append('text', data.text);
    if (image) fd.append('image', image);
    return this.http.post<Comment>(`${this.api}/locations/${locationId}/comments`, fd);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.api}/comments/${id}`);
  }
}
