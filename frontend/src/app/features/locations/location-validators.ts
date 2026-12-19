import { AbstractControl, ValidationErrors } from '@angular/forms';


export function parseFish(text: string): string[] {
  return text
    .split(',')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

/** Ciljna riba: bar jedna vrsta, svaka 2–80 znakova, najviše 20 (isto pravilo kao na serveru). */
export function fishList(control: AbstractControl<string>): ValidationErrors | null {
  const fish = parseFish(control.value ?? '');
  if (fish.length === 0) return { fishRequired: true };
  if (fish.length > 20) return { fishTooMany: true };
  if (fish.some((f) => f.length < 2 || f.length > 80)) return { fishLength: true };
  return null;
}


export function integer(control: AbstractControl<number | null>): ValidationErrors | null {
  const v = control.value;
  if (v === null || v === undefined) return null;
  return Number.isInteger(v) ? null : { integer: true };
}

export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;
export const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];


export function imageProblem(file: File): string | null {
  if (!IMAGE_TYPES.includes(file.type)) return 'Dozvoljeni formati slike: JPEG, PNG i WEBP.';
  if (file.size > MAX_IMAGE_BYTES) return 'Slika je veća od 5 MB.';
  return null;
}