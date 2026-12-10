#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f .env ]]; then
  umask 077
  jwt_secret="$(node -e "console.log(require('node:crypto').randomBytes(32).toString('hex'))")"
  admin_code="$(node -e "console.log(require('node:crypto').randomBytes(16).toString('hex'))")"
  if [[ -n "${CODESPACE_NAME:-}" && -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]]; then
    host="${CODESPACE_NAME}-3000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
    origin="https://$host"
    ws="wss://$host/ws"
  else
    origin="http://localhost:3000"
    ws="ws://localhost:3000/ws"
  fi
  cat > .env <<EOF
WORLD=world
PORT=3000
JWT_SECRET=$jwt_secret
ADMIN_CODE=$admin_code
SAVE_INTERVAL=60
PUBLIC_PLAYER_COLLISION=false
PUBLIC_MAX_UPLOAD_SIZE=12
PUBLIC_WS_URL=$ws
PUBLIC_API_URL=$origin/api
ASSETS=local
ASSETS_BASE_URL=$origin/assets
DB_URI=local
CLEAN=false
EOF
fi
npm ci
echo "Setup complete. Keep forwarded port 3000 private. Run npm run dev."
echo "This is a disposable development world, not a public service."
