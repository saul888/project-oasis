#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
node scripts/prepare-reality-lab.mjs
if [[ "${OASIS_BUILD_HALL:-0}" == 1 ]]; then node scripts/prepare-reality-hall.mjs; fi
if [[ "${OASIS_BUILD_REDUCED:-0}" == 1 ]]; then bash scripts/prepare-reality-reduced.sh; fi
out=world-reality-lab
mkdir -p "$out/engine"
tools_dir="$(mktemp -d)"
trap 'rm -rf "$tools_dir"' EXIT
npm install --prefix "$tools_dir" --no-audit --no-fund --save-exact playcanvas@2.24.3 esbuild@0.28.2
"$tools_dir/node_modules/.bin/esbuild" "$tools_dir/node_modules/playcanvas/build/playcanvas.mjs" --bundle --format=esm --platform=browser --outfile="$out/engine/playcanvas.mjs"
cp experiments/realworld/index.html experiments/realworld/viewer.js "$out/"
cp "$tools_dir/node_modules/playcanvas/LICENSE" "$out/engine/LICENSE"
python3 - "$out/apartment.sog" <<'PY'
import sys,zipfile,json
with zipfile.ZipFile(sys.argv[1]) as z:
    assert sum(i.file_size for i in z.infolist())<=250*1024*1024
    assert 'meta.json' in z.namelist()
    meta=json.loads(z.read('meta.json'))
    print('SOG_META',str(meta)[:2000])
PY
rm -rf "$tools_dir"
trap - EXIT
if [[ "${OASIS_PREPARE_ONLY:-0}" == 1 ]]; then exit 0; fi
echo "Reality Lab: keep forwarded port 3000 private. Original worlds are not touched."
exec python3 -m http.server 3000 --bind 0.0.0.0 --directory "$out"
