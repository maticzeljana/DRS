#!/bin/sh
# Pokreće ga nginx slika pri svakom startu kontejnera (/docker-entrypoint.d/).
# Pravi config.json iz env promenljivih, pa adresa backend-a može da se promeni
# bez novog build-a:  docker run -e API_URL=http://192.168.1.20:5000/api ...
set -eu

CONFIG=/usr/share/nginx/html/config.json
API_URL="${API_URL:-}"
SOCKET_URL="${SOCKET_URL:-}"

if [ -z "$API_URL" ] && [ -z "$SOCKET_URL" ]; then
  echo "runtime-config: API_URL nije zadat, ostaje config.json iz build-a."
  exit 0
fi

for value in "$API_URL" "$SOCKET_URL"; do
  case "$value" in
    *'"'*|*'\'*|*' '*) echo "runtime-config: neispravna adresa: $value" >&2; exit 1 ;;
  esac
done

API_URL="${API_URL:-http://localhost:5000/api}"
printf '{\n  "apiUrl": "%s",\n  "socketUrl": "%s"\n}\n' "$API_URL" "$SOCKET_URL" > "$CONFIG"
echo "runtime-config: apiUrl=$API_URL socketUrl=${SOCKET_URL:-(isti server kao API)}"
