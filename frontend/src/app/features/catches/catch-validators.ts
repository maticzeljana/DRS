import { AbstractControl, ValidationErrors } from '@angular/forms';

/** Datum ulova ne sme biti u budućnosti (isto pravilo kao na serveru). */
export function notInFuture(control: AbstractControl<string | null>): ValidationErrors | null {
  if (!control.value) return null;
  const today = new Date().toISOString().slice(0, 10);
  return control.value > today ? { future: true } : null;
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
