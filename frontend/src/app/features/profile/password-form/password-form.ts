import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { AbstractControl, NonNullableFormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { finalize } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { ApiErrorBody } from '../../../core/models/auth.model';
import { passwordValidator, passwordsMatch } from '../../auth/register/register.validators';

type FieldName = 'current_password' | 'new_password' | 'confirm_password';

/** Nova lozinka ne sme biti ista kao trenutna (server to takođe proverava). */
function passwordsDiffer(group: AbstractControl): ValidationErrors | null {
  const current = group.get('current_password')?.value;
  const next = group.get('new_password')?.value;
  return current && next && current === next ? { same: true } : null;
}

@Component({
  selector: 'app-password-form',
  imports: [ReactiveFormsModule],
  templateUrl: './password-form.html',
  styleUrl: './password-form.css',
})
export class PasswordForm {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly auth = inject(AuthService);

  protected readonly submitted = signal(false);
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);
  protected readonly showPasswords = signal(false);
  protected readonly generalError = signal<string | null>(null);

  protected readonly form = this.fb.group(
    {
      current_password: ['', [Validators.required]],
      new_password: ['', [Validators.required, passwordValidator]],
      confirm_password: ['', [Validators.required]],
    },
    { validators: [passwordsMatch('new_password', 'confirm_password'), passwordsDiffer] },
  );

  protected errorOf(name: FieldName): string | null {
    const control = this.form.controls[name];
    if (!(control.touched || this.submitted())) return null;

    const errors = control.errors ?? {};
    if (errors['server']) return errors['server'] as string;
    if (errors['required']) return 'Polje je obavezno.';
    if (errors['password']) return 'Lozinka mora imati 8 do 128 karaktera, bar jedno slovo i jednu cifru.';
    if (name === 'confirm_password' && this.form.errors?.['mismatch']) return 'Lozinke se ne poklapaju.';
    if (name === 'new_password' && this.form.errors?.['same']) {
      return 'Nova lozinka mora biti različita od trenutne.';
    }
    return null;
  }

  protected submit(): void {
    this.submitted.set(true);
    this.saved.set(false);
    this.generalError.set(null);
    this.form.markAllAsTouched();
    if (this.form.invalid || this.saving()) return;

    // confirm_password postoji samo na klijentu; server odbija nepoznata polja.
    const { current_password, new_password } = this.form.getRawValue();

    this.saving.set(true);
    this.auth
      .changePassword({ current_password, new_password })
      .pipe(finalize(() => this.saving.set(false)))
      .subscribe({
        next: () => {
          this.form.reset();
          this.submitted.set(false);
          this.showPasswords.set(false);
          this.saved.set(true);
        },
        error: (err: HttpErrorResponse) => this.handleError(err),
      });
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
    // 429: privremena blokada posle tri pogrešne lozinke (poruka servera navodi koliko minuta).
    this.generalError.set(body?.error ?? 'Došlo je do greške. Pokušajte ponovo.');
  }
}
