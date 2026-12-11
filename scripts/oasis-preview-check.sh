#!/usr/bin/env bash
set -euo pipefail
base="${1:-http://127.0.0.1:3000}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsS --max-time 15 "$base/health" > "$tmp/health.json"
curl -fsS --max-time 15 "$base/status" > "$tmp/status.json"
node --input-type=module - "$tmp" <<'NODE'
import fs from 'node:fs';
import assert from 'node:assert/strict';
const dir = process.argv[2];
const health = JSON.parse(fs.readFileSync(dir + '/health.json', 'utf8'));
const status = JSON.parse(fs.readFileSync(dir + '/status.json', 'utf8'));
assert.equal(health.status, 'ok');
assert.equal(status.protected, true);
assert.equal(typeof status.connectedCount, 'number');
assert.deepEqual(status.connectedUsers, []);
console.log('PASS health and minimized status');
NODE
for endpoint in upload-check upload; do
  if [[ "$endpoint" == upload ]]; then
    code="$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' -F 'file=@/dev/null;filename=test.glb' "$base/api/upload")"
  else
    code="$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' "$base/api/upload-check?filename=invalid")"
  fi
  [[ "$code" == 401 ]] || { echo "FAIL $endpoint expected 401 got $code"; exit 1; }
  echo "PASS $endpoint rejects unauthenticated requests"
done
echo "Smoke checks passed; browser, authorized upload and WebSocket tests still required."
