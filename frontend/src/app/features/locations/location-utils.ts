
export function apiErrorMessage(err: unknown, fallback: string): string {
  const body = (err as { error?: { error?: string } })?.error;
  return body?.error ?? fallback;
}