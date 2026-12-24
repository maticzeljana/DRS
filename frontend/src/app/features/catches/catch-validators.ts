import { AbstractControl, ValidationErrors, ValidatorFn } from '@angular/forms';

import { todayIso } from '../auth/register/register.validators';

/** Datum ulova ne sme biti u budućnosti. "Danas" se računa po LOKALNOM vremenu
 *  (todayIso), a ne po UTC-u, pa se današnji datum ne odbija oko ponoći. */
export function notInFuture(control: AbstractControl<string | null>): ValidationErrors | null {
  if (!control.value) return null;
  return control.value > todayIso() ? { future: true } : null;
}

/** Dužina teksta BEZ razmaka na početku i kraju (isto kao strip na serveru).
 *  Tekst od samih razmaka daje grešku 'blank', kao da je polje prazno. */
export function trimmedLength(min: number, max: number): ValidatorFn {
  return (control: AbstractControl<string | null>): ValidationErrors | null => {
    const raw = control.value ?? '';
    if (raw === '') return null; // prazno polje javlja Validators.required
    const length = raw.trim().length;
    if (length === 0) return { blank: true };
    if (length < min) return { minlength: { requiredLength: min, actualLength: length } };
    if (length > max) return { maxlength: { requiredLength: max, actualLength: length } };
    return null;
  };
}

/** Izvlači poruku iz {"error": "..."} odgovora backenda. */
export function apiErrorMessage(err: unknown, fallback: string): string {
  const body = (err as { error?: { error?: string } })?.error;
  return body?.error ?? fallback;
}

const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

/** Ista pravila kao save_image na serveru: JPEG/PNG/WEBP, najviše 5 MB. Vraća poruku ili null. */
export function imageError(file: File | null): string | null {
  if (!file) return null;
  if (!ALLOWED_IMAGE_TYPES.includes(file.type)) return 'Dozvoljeni formati slike: JPEG, PNG i WEBP.';
  if (file.size > MAX_IMAGE_BYTES) return 'Slika je veća od 5 MB.';
  return null;
}
