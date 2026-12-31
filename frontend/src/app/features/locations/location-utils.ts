
import { apiErrorMessage as sharedApiErrorMessage } from '../../shared/api-error';

export function apiErrorMessage(err: unknown, fallback: string): string {
  const body = (
    err as { error?: { error?: string; details?: Record<string, string[] | string> } }
  )?.error;
  if (body?.details) {
    const lines = Object.entries(body.details).map(
      ([field, msg]) => `${field}: ${Array.isArray(msg) ? msg.join(' ') : msg}`,
    );
    return `${body.error ?? 'Neispravni podaci.'} ${lines.join('; ')}`;
  }
  return body?.error ?? sharedApiErrorMessage(err, fallback);
}