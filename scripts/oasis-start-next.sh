#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OASIS_GENESIS_DIR=world-genesis-next
export WORLD=world-genesis-next
export OASIS_REALISTIC_PLANTS=1
export OASIS_EXPERIMENTAL_HUMAN=1
export OASIS_RESIDENTS=1
export OASIS_PHOTO_TEXTURES=1
bash scripts/oasis-cloud-setup.sh
if [[ ! -f "$OASIS_GENESIS_DIR/db.sqlite" ]]; then
  node scripts/prepare-genesis-scan.mjs
  node scripts/generate-genesis.mjs
  python3 scripts/prepare-genesis-avatar.py
  node scripts/prepare-genesis-sky.mjs
else
  for f in genesis.glb genesis-manifest.json genesis-human.vrm genesis-human.json genesis-human-LICENSE.txt genesis-sky.hdr; do
    [[ -f "$OASIS_GENESIS_DIR/$f" ]] || { echo "Existing Next world is missing $f; restore it rather than overwriting."; exit 1; }
  done
fi
echo "Starting separate Genesis Next world. Keep port 3000 private."
if [[ "${OASIS_PRODUCTION:-0}" == 1 ]]; then
  npm run build
  exec node build/index.js
fi
exec npm run dev
