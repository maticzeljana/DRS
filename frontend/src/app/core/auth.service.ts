import { HttpClient, HttpContext, HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, catchError, firstValueFrom, map, of, tap } from 'rxjs';

import { environment } from '../../environments/environment';
import { SKIP_UNAUTHORIZED_HANDLING } from './http-context';
import { ChangePasswordRequest, LoginRequest, LoginResponse, RegisterRequest } from './models/auth.model';
import { UpdateProfileRequest, User, UserRole } from './models/user.model';

const TOKEN_KEY = 'token';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly user = signal<User | null>(null);

  readonly currentUser = this.user.asReadonly();
  readonly isLoggedIn = computed(() => this.user() !== null);

  token(): string | null {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  }

  register(payload: RegisterRequest): Observable<User> {
    return this.http.post<User>(`${environment.apiUrl}/auth/register`, payload);
  }

  login(payload: LoginRequest): Observable<User> {
    return this.http.post<LoginResponse>(`${environment.apiUrl}/auth/login`, payload).pipe(
      tap((res) => {
        this.saveToken(res.access_token);
        this.user.set(res.user);
      }),
      map((res) => res.user),
    );
  }

  logout(): void {
    const token = this.token();
    this.clearSession();
    if (!token) return;

    const context = new HttpContext().set(SKIP_UNAUTHORIZED_HANDLING, true);
    this.http
      .post<void>(`${environment.apiUrl}/auth/logout`, {}, { headers: { Authorization: `Bearer ${token}` }, context })
      .subscribe({ error: () => undefined });
  }

  updateProfile(payload: UpdateProfileRequest): Observable<User> {
    return this.http
      .put<User>(`${environment.apiUrl}/users/me`, payload)
      .pipe(tap((user) => this.user.set(user)));
  }

  uploadProfileImage(file: File): Observable<User> {
    const form = new FormData();
    form.append('image', file);
    return this.http
      .put<User>(`${environment.apiUrl}/users/me/image`, form)
      .pipe(tap((user) => this.user.set(user)));
  }

  removeProfileImage(): Observable<User> {
    return this.http
      .delete<User>(`${environment.apiUrl}/users/me/image`)
      .pipe(tap((user) => this.user.set(user)));
  }

  changePassword(payload: ChangePasswordRequest): Observable<void> {
    return this.http
      .put<{ access_token: string }>(`${environment.apiUrl}/users/me/password`, payload)
      .pipe(
        tap((res) => this.saveToken(res.access_token)),
        map(() => undefined),
      );
  }

  clearSession(): void {
    try {
      localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* localStorage nedostupan */
    }
    this.user.set(null);
  }

  refreshUser(): Observable<User | null> {
    const context = new HttpContext().set(SKIP_UNAUTHORIZED_HANDLING, true);
    return this.http.get<User>(`${environment.apiUrl}/users/me`, { context }).pipe(
      tap((user) => this.user.set(user)),
      catchError((err: unknown) => {
        if (err instanceof HttpErrorResponse && err.status === 401) this.clearSession();
        return of(null);
      }),
    );
  }

  async restoreSession(): Promise<void> {
    if (!this.token()) return;
    await firstValueFrom(this.refreshUser());
  }

  hasRole(...roles: UserRole[]): boolean {
    const user = this.user();
    return user !== null && roles.includes(user.role);
  }

  private saveToken(token: string): void {
    try {
      localStorage.setItem(TOKEN_KEY, token);
    } catch {
      /* localStorage nedostupan */
    }
  }
}
