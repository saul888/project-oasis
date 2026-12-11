#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=world-human-studio
mkdir -p "$out/engine"
OASIS_GENESIS_DIR="$out" python3 scripts/prepare-genesis-avatar.py
OASIS_HUMAN_DIR="$out" python3 scripts/prepare-reality-human.py
tools_dir="$(mktemp -d)"
trap 'rm -rf "$tools_dir"' EXIT
npm install --prefix "$tools_dir" --no-audit --no-fund --save-exact playcanvas@2.24.3 esbuild@0.28.2
"$tools_dir/node_modules/.bin/esbuild" "$tools_dir/node_modules/playcanvas/build/playcanvas.mjs" --bundle --format=esm --platform=browser --outfile="$out/engine/playcanvas.mjs"
cp "$tools_dir/node_modules/playcanvas/LICENSE" "$out/engine/LICENSE"
cp experiments/human-studio/{index.html,studio.js} "$out/"
cp src/core/extras/humanMotion.js "$out/"
rm -rf "$tools_dir"
trap - EXIT
echo "Human Studio — port 3000. No worlds loaded. Keep port private."
exec python3 -m http.server 3000 --bind 0.0.0.0 --directory "$out"
