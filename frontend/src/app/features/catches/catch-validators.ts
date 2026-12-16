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
