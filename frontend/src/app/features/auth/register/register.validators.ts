import { AbstractControl, ValidationErrors, ValidatorFn } from '@angular/forms';

// Ista pravila kao na serveru (backend/api/schemas/auth.py).
const NAME_RE = /^\p{L}+(?:[ '\-]\p{L}+)*$/u;
const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

export const nameValidator: ValidatorFn = (control) => {
  const value = control.value as string;
  return !value || NAME_RE.test(value.trim()) ? null : { name: true };
};

export const passwordValidator: ValidatorFn = (control) => {
  const value = control.value as string;
  if (!value) return null; // "required" javlja prazno polje
  const ok =
    value.length >= 8 && value.length <= 128 && /\p{L}/u.test(value) && /\d/.test(value);
  return ok ? null : { password: true };
};

/** Lokalni današnji datum kao GGGG-MM-DD (toISOString bi dao UTC datum). */
export function todayIso(now: Date = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}

export function birthDateValidator(now: Date = new Date()): ValidatorFn {
  return (control) => {
    const value = control.value as string;
    if (!value) return null;
    const match = ISO_DATE_RE.exec(value);
    if (!match) return { invalidDate: true };
    const [, year, month, day] = match.map(Number);
    const parsed = new Date(year, month - 1, day);
    if (parsed.getMonth() !== month - 1 || parsed.getDate() !== day) return { invalidDate: true };
    if (value > todayIso(now)) return { futureDate: true };
    if (year < now.getFullYear() - 120) return { tooOld: true };
    return null;
  };
}

export function passwordsMatch(passwordKey: string, confirmKey: string): ValidatorFn {
  return (group: AbstractControl): ValidationErrors | null => {
    const password = group.get(passwordKey)?.value;
    const confirm = group.get(confirmKey)?.value;
    return password && confirm && password !== confirm ? { mismatch: true } : null;
  };
}
