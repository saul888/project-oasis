#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo 'OASIS Programmable Reality: research prototype on private port 3000.'
echo 'Stop any previous OASIS server first. No existing worlds or databases will be changed.'
exec python3 -m http.server 3000 --bind 0.0.0.0 --directory experiments/reality-engine
