#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
cleanup() {
  for pid in $(jobs -pr); do kill "$pid" 2>/dev/null || true; done
  rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 0' INT TERM
if ! python3.12 -c 'import PIL, shapely; assert PIL.__version__ == "12.2.0" and shapely.__version__ == "2.1.2"' 2>/dev/null; then
  python3.12 -m pip install --only-binary=:all: --target "$tmp/libs" Pillow==12.2.0 shapely==2.1.2
  export PYTHONPATH="$tmp/libs"
fi
python3.12 scripts/build_pages.py "$tmp/site"
if curl -fsS --max-time 2 http://127.0.0.1:8765/ -o "$tmp/current" 2>/dev/null; then
  cmp -s "$tmp/current" index.html || { echo "Port 8765 is already in use"; exit 1; }
else
  python3.12 -m http.server 8765 --bind 127.0.0.1 &
fi
python3.12 -m http.server 8766 --bind 127.0.0.1 --directory "$tmp/site" &
preview=$!
echo 'Source http://localhost:8765/ | Pages preview http://localhost:8766/'
wait "$preview"
