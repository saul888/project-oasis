#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export WORLD=world-reality-session
export OASIS_RESIDENTS=0
export DB_URI=local
export ASSETS=local
export CLEAN=false
bash scripts/oasis-cloud-setup.sh
OASIS_BUILD_HALL=1 OASIS_PREPARE_ONLY=1 bash scripts/oasis-start-reality-lab.sh
image_tools=$(mktemp -d)
trap 'rm -rf "$image_tools"' EXIT
python3 -m venv "$image_tools/venv"
"$image_tools/venv/bin/pip" install --disable-pip-version-check Pillow==12.0.0
"$image_tools/venv/bin/python" scripts/prepare-reality-collision.py
OASIS_GENESIS_DIR=world-reality-lab python3 scripts/prepare-genesis-avatar.py
python3 scripts/prepare-reality-human.py
rm -rf "$image_tools"
trap - EXIT
./node_modules/.bin/esbuild experiments/realworld/session.js --bundle --format=esm --platform=browser --outfile=world-reality-lab/session.js
echo "Starting private captured-world session. Genesis and Genesis Next are not modified."
npm run build
exec node build/index.js
