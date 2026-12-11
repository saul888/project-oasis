#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# This launcher is only for a private Codespaces/local preview.
# Preserve the generated model once a database has been initialized.
bash scripts/oasis-cloud-setup.sh
if [[ -f world-genesis/db.sqlite ]]; then
  if [[ ! -f world-genesis/genesis.glb || ! -f world-genesis/genesis-manifest.json ]]; then
    echo "Existing Genesis database found; original model/manifest missing. Restore rather than regenerate."
    exit 1
  fi
else
  OASIS_PHOTO_TEXTURES=1 node scripts/generate-genesis.mjs
fi
node scripts/prepare-genesis-sky.mjs || echo "Photographic sky unavailable; using daylight fallback."
echo "Starting private Genesis on port 3000. Keep the forwarded port private."
WORLD=world-genesis npm run dev
