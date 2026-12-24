// Za Vercel (i svaki build server): pre build-a upisuje public/config.json iz
// env promenljivih API_URL i SOCKET_URL. Ako nisu zadate, fajl ostaje kakav jeste.
import { writeFileSync } from 'node:fs';

const apiUrl = (process.env.API_URL || '').trim();
const socketUrl = (process.env.SOCKET_URL || '').trim();

if (!apiUrl) {
  console.log('write-config: API_URL nije zadat, ostaje postojeći public/config.json.');
  process.exit(0);
}
for (const value of [apiUrl, socketUrl].filter(Boolean)) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'http:' && url.protocol !== 'https:') throw new Error();
  } catch {
    console.error(`write-config: neispravna adresa: ${value}`);
    process.exit(1);
  }
}
const config = { apiUrl, socketUrl };
writeFileSync(new URL('../public/config.json', import.meta.url), JSON.stringify(config, null, 2) + '\n');
console.log(`write-config: apiUrl=${apiUrl} socketUrl=${socketUrl || '(isti server kao API)'}`);
