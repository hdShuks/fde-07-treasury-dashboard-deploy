#!/usr/bin/env bash
# Post-deploy smoke test: fails if any endpoint is unhealthy.
set -euo pipefail
BASE="${1:-http://localhost:8080}"
for i in $(seq 1 30); do
  if curl -fsS "$BASE/healthz" >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -fsS "$BASE/healthz" >/dev/null
for path in /api/summary /api/positions /api/liquidity /api/stablecoin /api/alerts; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "$BASE$path")
  echo "$path -> $code"
  [ "$code" = "200" ] || { echo "smoke test failed on $path"; exit 1; }
done
curl -fsS "$BASE/api/summary" | python3 -c "import json,sys; d=json.load(sys.stdin); assert d['currencies']==6, d; print('summary ok:', d)"
