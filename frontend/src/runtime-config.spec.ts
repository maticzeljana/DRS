import { loadRuntimeConfig, resolveRuntimeConfig, RuntimeConfig } from './runtime-config';

const DEFAULTS: RuntimeConfig = { apiUrl: 'http://localhost:5000/api', socketUrl: 'http://localhost:5000' };

function fakeFetch(body: unknown, ok = true): typeof fetch {
  return (async () => ({ ok, json: async () => body })) as unknown as typeof fetch;
}

describe('runtime-config', () => {
  it('uzima adresu API-ja i socketa iz config.json', () => {
    const cfg = resolveRuntimeConfig(
      { apiUrl: 'http://192.168.1.20:5000/api/', socketUrl: 'http://192.168.1.20:5000' },
      DEFAULTS,
    );
    expect(cfg).toEqual({ apiUrl: 'http://192.168.1.20:5000/api', socketUrl: 'http://192.168.1.20:5000' });
  });

  it('bez socketUrl koristi server API-ja', () => {
    const cfg = resolveRuntimeConfig({ apiUrl: 'https://drs-engine.onrender.com/api' }, DEFAULTS);
    expect(cfg.socketUrl).toBe('https://drs-engine.onrender.com');
  });

  it('neispravne vrednosti zamenjuje podrazumevanim', () => {
    expect(resolveRuntimeConfig({ apiUrl: 'ftp://x', socketUrl: 42 }, DEFAULTS)).toEqual(DEFAULTS);
    expect(resolveRuntimeConfig(null, DEFAULTS)).toEqual(DEFAULTS);
  });

  it('upisuje vrednosti u environment objekat', async () => {
    const env = { ...DEFAULTS };
    await loadRuntimeConfig(env, fakeFetch({ apiUrl: 'http://10.0.0.5:5000/api' }));
    expect(env).toEqual({ apiUrl: 'http://10.0.0.5:5000/api', socketUrl: 'http://10.0.0.5:5000' });
  });

  it('kada config.json ne postoji ostaju podrazumevane vrednosti', async () => {
    const env = { ...DEFAULTS };
    await loadRuntimeConfig(env, fakeFetch({}, false));
    expect(env).toEqual(DEFAULTS);
    await loadRuntimeConfig(env, (async () => { throw new Error('offline'); }) as unknown as typeof fetch);
    expect(env).toEqual(DEFAULTS);
  });
});
