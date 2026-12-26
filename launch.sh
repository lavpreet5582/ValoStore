#!/bin/bash
set -eu
preview=0
if [[ -z "${MONGODB_URL:-}" ]]; then
  preview=1
  export CATALOG_ONLY=1
  export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
fi
: "${JWT_SECRET:?Missing signing secret}"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
api=$!
env -i SUPPORT_EMAIL="${SUPPORT_EMAIL:-}" CATALOG_ONLY="$preview" PATH="$PATH" NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT="${PORT:-10000}" node web/server.js &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true; wait || true' EXIT
trap 'exit 0' TERM INT
wait -n
exit 1
