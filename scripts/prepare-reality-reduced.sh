#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=world-reality-lab
node scripts/prepare-reality-lab.mjs
if python3 - <<'PY'
import pathlib,hashlib,json,zipfile
p=pathlib.Path('world-reality-lab')
try:
    original=json.loads((p/'capture.json').read_text())
    manifest=json.loads((p/'reduced.json').read_text())
    data=(p/'apartment-reduced.sog').read_bytes()
    assert manifest['derivedFrom']==original['sha256']
    assert manifest['sha256']==hashlib.sha256(data).hexdigest()
    assert len(data)==manifest['bytes']<original['bytes']
    with zipfile.ZipFile(p/'apartment-reduced.sog') as z:
        assert json.loads(z.read('meta.json'))['count']==manifest['count']==240000
except Exception:
    raise SystemExit(1)
print('REALITY_REDUCED cached',manifest['bytes'])
PY
then exit 0; fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
npm install --prefix "$tmp" --no-audit --no-fund --save-exact @playcanvas/splat-transform@3.13.1
cli="$tmp/node_modules/.bin/splat-transform"
"$cli" -g cpu "$root/apartment.sog" --decimate 240000 "$tmp/reduced.ply"
"$cli" -g cpu "$tmp/reduced.ply" --filter-harmonics 0 "$tmp/reduced.sog"
python3 - "$tmp/reduced.sog" <<'PY'
import pathlib,hashlib,json,zipfile,sys
root=pathlib.Path('world-reality-lab')
original=json.loads((root/'capture.json').read_text())
p=pathlib.Path(sys.argv[1])
data=p.read_bytes()
assert len(data)<original['bytes']
with zipfile.ZipFile(p) as z:
    meta=json.loads(z.read('meta.json'))
assert meta['count']==240000
result={'source':original['source'],'author':original['author'],'license':original['license'],'derivedFrom':original['sha256'],'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'count':meta['count'],'changes':'merged Gaussians to 240000; removed view-dependent spherical harmonics'}
(root/'apartment-reduced.sog.tmp').write_bytes(data)
(root/'apartment-reduced.sog.tmp').replace(root/'apartment-reduced.sog')
(root/'reduced.json.tmp').write_text(json.dumps(result,indent=2))
(root/'reduced.json.tmp').replace(root/'reduced.json')
print('REALITY_REDUCED',json.dumps(result))
PY
