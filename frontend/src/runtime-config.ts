/**
 * Adresa API-ja i socketa se čita PRI POKRETANJU iz /config.json, a ne pri build-u.
 * Tako ista Docker slika (ili isti build) radi na bilo kom računaru: menja se samo
 * config.json (u Docker-u ga pravi docker/40-runtime-config.sh iz API_URL i SOCKET_URL).
 *
 * Ako config.json ne postoji ili je neispravan, ostaju vrednosti iz environment.ts.
 */
export interface RuntimeConfig {
  apiUrl: string;
  socketUrl: string;
}

function isHttpUrl(value: unknown): value is string {
  if (typeof value !== 'string' || value.trim() === '') return false;
  try {
    const url = new URL(value);
    return url.protocol === 'http:' || url.protocol === 'https:';
  } catch {
    return false;
  }
}

/** Ako socketUrl nije zadat, socket je na istom serveru kao API (samo origin). */
export function resolveRuntimeConfig(raw: unknown, fallback: RuntimeConfig): RuntimeConfig {
  const data = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
  const apiUrl = isHttpUrl(data['apiUrl']) ? data['apiUrl'].trim().replace(/\/+$/, '') : fallback.apiUrl;
  const socketUrl = isHttpUrl(data['socketUrl'])
    ? data['socketUrl'].trim().replace(/\/+$/, '')
    : isHttpUrl(data['apiUrl'])
      ? new URL(apiUrl).origin
      : fallback.socketUrl;
  return { apiUrl, socketUrl };
}

/** Učitava config.json i upisuje vrednosti u `target` (objekat environment). */
export async function loadRuntimeConfig(
  target: RuntimeConfig,
  fetchFn: typeof fetch = fetch,
): Promise<RuntimeConfig> {
  let raw: unknown = null;
  try {
    const response = await fetchFn('config.json', { cache: 'no-store' });
    if (response.ok) raw = await response.json();
  } catch {
    raw = null; // nema fajla ili nije JSON: ostaju podrazumevane vrednosti
  }
  return Object.assign(target, resolveRuntimeConfig(raw, { ...target }));
}
