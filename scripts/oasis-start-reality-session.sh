#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export WORLD=world-reality-session
export OASIS_RESIDENTS=0
export DB_URI=local
export ASSETS=local
export CLEAN=false
bash scripts/oasis-cloud-setup.sh
OASIS_PREPARE_ONLY=1 bash scripts/oasis-start-reality-lab.sh
./node_modules/.bin/esbuild experiments/realworld/session.js --bundle --format=esm --platform=browser --outfile=world-reality-lab/session.js
echo "Starting private captured-world session. Genesis and Genesis Next are not modified."
npm run build
exec node build/index.js
