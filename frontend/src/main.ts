import { environment } from './environments/environment';
import { loadRuntimeConfig } from './runtime-config';

// Prvo se učita config.json (adresa API-ja i socketa), pa tek onda ostatak aplikacije.
// Ostatak se uvozi dinamički, da bi svi servisi i interceptor već videli pravu adresu.
loadRuntimeConfig(environment)
  .then(() => import('./bootstrap'))
  .then(({ bootstrap }) => bootstrap())
  .catch((err) => console.error(err));
