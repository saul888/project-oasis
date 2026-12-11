#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=world-reality-chamber
mkdir -p "$out/vendor"
cp experiments/reality-engine/{index.html,engine.mjs,demo.mjs,chamber.html,chamber-ui.mjs,continuous.mjs,manipulation.html,manipulation-ui.mjs,manipulation.mjs,perception.html,perception-ui.mjs,perception.mjs,active-perception.mjs,object-discovery.mjs,adaptive-task.html,adaptive-task.mjs,adaptive-task-ui.mjs} "$out/"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
npm install --prefix "$tmp" --no-audit --no-fund --save-exact three@0.173.0
cp "$tmp/node_modules/three/build/"{three.module.js,three.core.js} "$out/vendor/"
cp "$tmp/node_modules/three/LICENSE" "$out/vendor/LICENSE"
rm -rf "$tmp"
trap - EXIT
echo 'Open /chamber.html /manipulation.html /perception.html or /adaptive-task.html on the private port 3000. Existing worlds are unchanged.'
exec python3 -m http.server 3000 --bind 0.0.0.0 --directory "$out"
