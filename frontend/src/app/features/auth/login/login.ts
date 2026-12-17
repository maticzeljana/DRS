import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { ApiErrorBody } from '../../../core/models/auth.model';

const DEFAULT_REDIRECT = '/locations';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  protected readonly currentUser = this.auth.currentUser;
  protected readonly sessionExpired = this.route.snapshot.queryParamMap.get('reason') === 'expired';

  protected readonly submitted = signal(false);
  protected readonly loading = signal(false);
  protected readonly showPassword = signal(false);
  protected readonly generalError = signal<string | null>(null);

  protected readonly form = this.fb.group({
    email: ['', [Validators.required, Validators.email, Validators.maxLength(120)]],
    password: ['', [Validators.required]],
  });

  protected errorOf(name: 'email' | 'password'): string | null {
    const control = this.form.controls[name];
    if (!(control.touched || this.submitted())) return null;
    const errors = control.errors ?? {};
    if (errors['server']) return errors['server'] as string;
    if (errors['required']) return 'Polje je obavezno.';
    if (errors['email']) return 'Neispravan imejl.';
    if (errors['maxlength']) return `Najviše ${errors['maxlength'].requiredLength} karaktera.`;
    return null;
  }

  protected submit(): void {
    this.submitted.set(true);
    this.generalError.set(null);
    this.form.markAllAsTouched();
    if (this.form.invalid || this.loading()) return;

    const { email, password } = this.form.getRawValue();
    this.loading.set(true);
    this.auth
      .login({ email: email.trim(), password })
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: () => void this.router.navigateByUrl(this.redirectTarget()),
        error: (err: HttpErrorResponse) => this.handleError(err),
      });
  }

  protected continueToApp(): void {
    void this.router.navigateByUrl(this.redirectTarget());
  }

  protected logout(): void {
    this.auth.logout();
  }

  /** returnUrl se prihvata samo ako je putanja unutar aplikacije (sprečava otvoreno preusmeravanje). */
  private redirectTarget(): string {
    const url = this.route.snapshot.queryParamMap.get('returnUrl');
    const safe = !!url && /^\/(?!\/)/.test(url) && !url.startsWith('/auth');
    return safe ? url : DEFAULT_REDIRECT;
  }

  private handleError(err: HttpErrorResponse): void {
    const body = err.error as Partial<ApiErrorBody> | null;

    if (err.status === 0) {
      this.generalError.set('Server nije dostupan. Pokušajte ponovo kasnije.');
      return;
    }
    if (err.status === 400 && body?.details) {
      const unmatched: string[] = [];
      for (const [field, messages] of Object.entries(body.details)) {
        const control = this.form.get(field);
        if (control) {
          control.setErrors({ server: messages[0] });
          control.markAsTouched();
        } else {
          unmatched.push(...messages);
        }
      }
      if (unmatched.length) this.generalError.set(unmatched.join(' '));
      return;
    }
    // 401: "Pogrešan imejl ili lozinka." (kasnije i poruka o privremenoj blokadi)
    this.generalError.set(body?.error ?? 'Došlo je do greške. Pokušajte ponovo.');
  }
}
