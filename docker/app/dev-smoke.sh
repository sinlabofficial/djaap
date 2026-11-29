#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
tmp="$(mktemp -d)"
suffix="${tmp##*.}"
project="djaapp-dev-smoke-${suffix,,}"
compose=(docker compose --project-name "$project" -f "$root/compose.yaml" -f "$tmp/compose.yaml")

cleanup() {
    local status=$?
    if [ "$status" -ne 0 ]; then
        "${compose[@]}" ps -a >&2 || true
        "${compose[@]}" logs --no-color --tail 60 >&2 || true
    fi
    "${compose[@]}" down --volumes --rmi local >/dev/null 2>&1 || true
    rm -rf -- "$tmp"
}
trap cleanup EXIT

cat > "$tmp/compose.yaml" <<'YAML'
services:
  db:
    ports: !reset []
  web:
    ports: !override
      - "127.0.0.1::8000"
YAML

"${compose[@]}" up -d --build web
address="$("${compose[@]}" port web 8000)"

for _ in $(seq 1 30); do
    if status="$(curl --connect-timeout 1 --max-time 2 --silent --output /dev/null \
        --write-out '%{http_code}' "http://$address/dashboard/login/")"; then
        if [ "$status" != "200" ]; then
            echo "development smoke failed: expected HTTP 200, got HTTP $status" >&2
            exit 1
        fi
        "${compose[@]}" exec -T web python backend/manage.py migrate --check
        echo "development smoke passed: fresh PostgreSQL, login HTTP 200, no pending migrations"
        exit 0
    fi
    sleep 1
done

echo "development smoke failed: web did not respond on $address" >&2
exit 1
