import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { finalize } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { ApiErrorBody } from '../../../core/models/auth.model';
import { GENDER_OPTIONS, ROLE_LABELS, UpdateProfileRequest, User } from '../../../core/models/user.model';
import { birthDateValidator, nameValidator, todayIso } from '../../auth/register/register.validators';
import { PasswordForm } from '../password-form/password-form';

type FieldName = keyof UpdateProfileRequest;

const MAX_IMAGE_BYTES = 5 * 1024 * 1024; // isto ograničenje kao na serveru
const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

@Component({
  selector: 'app-profile',
  imports: [ReactiveFormsModule, PasswordForm],
  templateUrl: './profile.html',
  styleUrl: './profile.css',
})
export class Profile implements OnInit {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly auth = inject(AuthService);

  protected readonly user = this.auth.currentUser;
  protected readonly today = todayIso();
  protected readonly genders = GENDER_OPTIONS;

  protected readonly roleLabel = computed(() => {
    const u = this.user();
    return u ? ROLE_LABELS[u.role] : '';
  });
  protected readonly initials = computed(() => {
    const u = this.user();
    return u ? `${u.first_name.charAt(0)}${u.last_name.charAt(0)}`.toUpperCase() : '';
  });
  protected readonly memberSince = computed(() => {
    const u = this.user();
    return u
      ? new Intl.DateTimeFormat('sr-Latn-RS', { day: 'numeric', month: 'long', year: 'numeric' }).format(
          new Date(u.created_at),
        )
      : '';
  });

  protected readonly submitted = signal(false);
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);
  protected readonly generalError = signal<string | null>(null);

  protected readonly imageBusy = signal(false);
  protected readonly imageError = signal<string | null>(null);

  protected readonly form = this.fb.group({
    first_name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(50), nameValidator]],
    last_name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(50), nameValidator]],
    email: ['', [Validators.required, Validators.email, Validators.maxLength(120)]],
    birth_date: ['', [Validators.required, birthDateValidator()]],
    gender: ['', [Validators.required]],
    country: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(60)]],
    street: ['', [Validators.required, Validators.maxLength(100)]],
    street_number: ['', [Validators.required, Validators.maxLength(20)]],
  });

  ngOnInit(): void {
    const current = this.user();
    if (current) this.fillForm(current);
    this.form.valueChanges.subscribe(() => this.saved.set(false));
  }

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
    if (errors['invalidDate']) return 'Unesite ispravan datum.';
    if (errors['futureDate']) return 'Datum rođenja ne može biti u budućnosti.';
    if (errors['tooOld']) return 'Datum rođenja nije realan.';
    return null;
  }

  protected submit(): void {
    this.submitted.set(true);
    this.saved.set(false);
    this.generalError.set(null);
    this.form.markAllAsTouched();
    if (this.form.invalid || this.saving()) return;

    const raw = this.form.getRawValue();
    const payload = {
      ...raw,
      first_name: raw.first_name.trim(),
      last_name: raw.last_name.trim(),
      email: raw.email.trim(),
      country: raw.country.trim(),
      street: raw.street.trim(),
      street_number: raw.street_number.trim(),
    } as UpdateProfileRequest;

    this.saving.set(true);
    this.auth
      .updateProfile(payload)
      .pipe(finalize(() => this.saving.set(false)))
      .subscribe({
        next: (user) => {
          this.fillForm(user);
          this.saved.set(true);
        },
        error: (err: HttpErrorResponse) => this.handleError(err),
      });
  }

  /** Odustani: vrati polja na sačuvane vrednosti. */
  protected cancel(): void {
    const current = this.user();
    if (current) this.fillForm(current);
    this.generalError.set(null);
  }

  protected onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ''; // da isti fajl može ponovo da se izabere
    if (!file) return;

    this.imageError.set(this.checkImage(file));
    if (this.imageError()) return;

    this.imageBusy.set(true);
    this.auth
      .uploadProfileImage(file)
      .pipe(finalize(() => this.imageBusy.set(false)))
      .subscribe({ error: (err: HttpErrorResponse) => this.imageError.set(this.apiMessage(err)) });
  }

  protected removeImage(): void {
    this.imageError.set(null);
    this.imageBusy.set(true);
    this.auth
      .removeProfileImage()
      .pipe(finalize(() => this.imageBusy.set(false)))
      .subscribe({ error: (err: HttpErrorResponse) => this.imageError.set(this.apiMessage(err)) });
  }

  private checkImage(file: File): string | null {
    if (!IMAGE_TYPES.includes(file.type)) return 'Dozvoljeni formati slike: JPEG, PNG i WEBP.';
    if (file.size === 0) return 'Fajl je prazan.';
    if (file.size > MAX_IMAGE_BYTES) return 'Slika je veća od 5 MB.';
    return null;
  }

  private fillForm(u: User): void {
    this.form.reset({
      first_name: u.first_name,
      last_name: u.last_name,
      email: u.email,
      birth_date: u.birth_date,
      gender: u.gender,
      country: u.country,
      street: u.street,
      street_number: u.street_number,
    });
    this.submitted.set(false);
  }

  private apiMessage(err: HttpErrorResponse): string {
    if (err.status === 0) return 'Server nije dostupan. Pokušajte ponovo kasnije.';
    return (err.error as Partial<ApiErrorBody> | null)?.error ?? 'Došlo je do greške. Pokušajte ponovo.';
  }

  private handleError(err: HttpErrorResponse): void {
    const body = err.error as Partial<ApiErrorBody> | null;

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
    this.generalError.set(this.apiMessage(err));
  }
}
