const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

export function imageError(file: File | null): string | null {
  if (!file) return null;
  if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
    return 'Dozvoljeni formati slike: JPEG, PNG i WEBP.';
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return 'Slika je veća od 5 MB.';
  }
  return null;
}
