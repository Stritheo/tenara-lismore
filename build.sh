#!/usr/bin/env bash
# Rebuild the release from source. Needs Python 3.11+, python-pptx 1.0.2 for the slides,
# Node with Playwright (Chromium) for map PNGs, checks and the walkthrough, and ffmpeg for the MP4.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$ROOT/release/v0.1.0}"
python3 -I "$ROOT/inputs/starter/check.py"
python3 -I -m unittest discover -s "$ROOT/tests"
python3 -I "$ROOT/model/build.py" --out "$OUT"
python3 -I "$ROOT/inputs/starter/check.py" "$OUT/data/oracle-actual.json"
python3 -I "$ROOT/web/build_html.py" --release "$OUT"
mkdir -p "$OUT/maps"
node "$ROOT/tools/render_maps.cjs" "$OUT/Tenara-Lismore-simulator.html" "$OUT/maps"
node "$ROOT/tools/verify_html.cjs" "$OUT"
python3 "$ROOT/slides/build_pptx.py" --release "$OUT"
if [ "${WALKTHROUGH:-1}" = "1" ]; then
  TMPV="$(mktemp -d)"
  node "$ROOT/tools/walkthrough.cjs" "$OUT/Tenara-Lismore-simulator.html" "$TMPV" >/dev/null
  ffmpeg -loglevel error -y -i "$TMPV"/*.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart -crf 26 "$OUT/Tenara-Lismore-walkthrough.mp4"
  rm -rf "$TMPV"
fi
python3 -I "$ROOT/tools/finalise_manifest.py" "$OUT"
echo "release built at $OUT"
