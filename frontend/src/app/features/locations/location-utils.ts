
import { apiErrorMessage as sharedApiErrorMessage } from '../../shared/api-error';


const FIELD_LABELS: Record<string, string> = {
  name: 'Naziv',
  latitude: 'Geografska širina',
  longitude: 'Geografska dužina',
  water_type: 'Tip vode',
  target_fish: 'Ciljna riba',
  season: 'Sezona',
  time_of_day: 'Doba dana',
  duration: 'Trajanje izleta',
  difficulty: 'Težina ribolova',
  anglers_count: 'Broj ribolovaca',
  equipment: 'Oprema i mamci',
  technique: 'Koraci / tehnika',
  tags: 'Oznake',
  value: 'Ocena',
};


function flatten(msg: unknown): string {
  if (Array.isArray(msg)) return msg.join(' ');
  if (msg && typeof msg === 'object') return Object.values(msg).map(flatten).join(' ');
  return String(msg);
}

export function apiErrorMessage(err: unknown, fallback: string): string {
  const body = (
    err as { error?: { error?: string; details?: Record<string, unknown> } }
  )?.error;
  if (body?.details) {
    const lines = Object.entries(body.details).map(
      ([field, msg]) => `${FIELD_LABELS[field] ?? field}: ${flatten(msg)}`,
    );
    return `${body.error ?? 'Neispravni podaci.'} ${lines.join('; ')}`;
  }
  return body?.error ?? sharedApiErrorMessage(err, fallback);
}