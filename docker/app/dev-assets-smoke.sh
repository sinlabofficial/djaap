#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
tmp="$(mktemp -d)"
suffix="${tmp##*.}"
project="djaapp-assets-${suffix,,}"
compose=(docker compose --project-name "$project" -f "$root/compose.yaml" -f "$tmp/compose.yaml")

cleanup() {
    if [ "$?" -ne 0 ]; then
        "${compose[@]}" logs --no-color --tail 40 web tailwind >&2 || true
    fi
    "${compose[@]}" down --volumes --rmi local >/dev/null 2>&1 || true
    rm -rf -- "$tmp"
}
trap cleanup EXIT

cp -R "$root/frontend" "$tmp/frontend"
export DEV_ASSETS_SMOKE_FRONTEND="$tmp/frontend"
cat > "$tmp/compose.yaml" <<'YAML'
services:
  db:
    ports: !reset []
  web:
    ports: !override
      - "127.0.0.1::8000"
  tailwind:
    volumes:
      - ${DEV_ASSETS_SMOKE_FRONTEND}:/app/frontend:ro
YAML

"${compose[@]}" up -d --build web tailwind
address="$("${compose[@]}" port web 8000)"
css="$tmp/main.css"

wait_for_utility() {
    local utility="$1"
    for _ in $(seq 1 30); do
        if curl --connect-timeout 1 --max-time 2 --fail --silent \
            "http://$address/static/bundles/main.css" -o "$css" &&
            grep -Fq -- "$utility" "$css"; then
            return 0
        fi
        sleep 1
    done
    echo "development assets smoke failed: Django CSS lacks $utility" >&2
    return 1
}

wait_for_utility '.flex'
printf '<div class="z-[98765]"></div>\n' > "$tmp/frontend/assets-smoke.html"
wait_for_utility '.z-\[98765\]'
echo 'development assets smoke passed: Django serves CSS rebuilt after a template change'
