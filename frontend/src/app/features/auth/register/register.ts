import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { ApiErrorBody, RegisterRequest } from '../../../core/models/auth.model';
import { Gender, User } from '../../../core/models/user.model';
import {
  birthDateValidator,
  nameValidator,
  passwordValidator,
  passwordsMatch,
  todayIso,
} from './register.validators';

type FieldName =
  | 'first_name'
  | 'last_name'
  | 'email'
  | 'password'
  | 'confirm_password'
  | 'birth_date'
  | 'gender'
  | 'country'
  | 'street'
  | 'street_number';

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './register.html',
  styleUrl: './register.css',
})
export class Register {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly auth = inject(AuthService);

  protected readonly today = todayIso();
  protected readonly genders: { value: Gender; label: string }[] = [
    { value: 'male', label: 'Muški' },
    { value: 'female', label: 'Ženski' },
    { value: 'other', label: 'Drugo' },
  ];

  protected readonly submitted = signal(false);
  protected readonly loading = signal(false);
  protected readonly showPassword = signal(false);
  protected readonly generalError = signal<string | null>(null);
  protected readonly createdUser = signal<User | null>(null);

  protected readonly form = this.fb.group(
    {
      first_name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(50), nameValidator]],
      last_name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(50), nameValidator]],
      email: ['', [Validators.required, Validators.email, Validators.maxLength(120)]],
      password: ['', [Validators.required, passwordValidator]],
      confirm_password: ['', [Validators.required]],
      birth_date: ['', [Validators.required, birthDateValidator()]],
      gender: ['', [Validators.required]],
      country: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(60)]],
      street: ['', [Validators.required, Validators.maxLength(100)]],
      street_number: ['', [Validators.required, Validators.maxLength(20)]],
    },
    { validators: passwordsMatch('password', 'confirm_password') },
  );

  /** Poruka greške za polje, ili null ako treba ništa da se prikaže. */
  protected errorOf(name: FieldName): string | null {
    const control = this.form.controls[name];
    if (!(control.touched || this.submitted())) return null;

    const errors = control.errors ?? {};
    if (errors['server']) return errors['server'] as string;
    if (errors['required']) return 'Polje je obavezno.';
    if (errors['minlength']) return `Najmanje ${errors['minlength'].requiredLength} karaktera.`;
    if (errors['maxlength']) return `Najviše ${errors['maxlength'].requiredLength} karaktera.`;
    if (errors['email']) return 'Neispravan imejl.';
    if (errors['name']) return 'Dozvoljena su samo slova, razmak, apostrof i crtica.';
    if (errors['password']) {
      return 'Lozinka mora imati 8 do 128 karaktera, bar jedno slovo i jednu cifru.';
    }
    if (errors['invalidDate']) return 'Unesite ispravan datum.';
    if (errors['futureDate']) return 'Datum rođenja ne može biti u budućnosti.';
    if (errors['tooOld']) return 'Datum rođenja nije realan.';
    if (name === 'confirm_password' && this.form.errors?.['mismatch']) {
      return 'Lozinke se ne poklapaju.';
    }
    return null;
  }

  protected submit(): void {
    this.submitted.set(true);
    this.generalError.set(null);
    this.form.markAllAsTouched();
    if (this.form.invalid || this.loading()) return;

    // confirm_password postoji samo na klijentu; server odbija nepoznata polja.
    const { confirm_password: _confirm, ...rest } = this.form.getRawValue();
    const payload = { ...rest, email: rest.email.trim() } as RegisterRequest;

    this.loading.set(true);
    this.auth
      .register(payload)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (user) => this.createdUser.set(user),
        error: (err: HttpErrorResponse) => this.handleError(err),
      });
  }

  protected reset(): void {
    this.form.reset();
    this.submitted.set(false);
    this.generalError.set(null);
    this.createdUser.set(null);
  }

  private handleError(err: HttpErrorResponse): void {
    const body = err.error as Partial<ApiErrorBody> | null;

    if (err.status === 0) {
      this.generalError.set('Server nije dostupan. Pokušajte ponovo kasnije.');
      return;
    }
    if (err.status === 409) {
      this.form.controls.email.setErrors({ server: body?.error ?? 'Imejl je već zauzet.' });
      this.form.controls.email.markAsTouched();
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
    this.generalError.set(body?.error ?? 'Došlo je do greške. Pokušajte ponovo.');
  }
}
