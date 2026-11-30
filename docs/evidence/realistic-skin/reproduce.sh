#!/bin/sh
# Rebuild and assess the lab offline without touching an existing scene or profile.
set -eu
: "${1:?Pass a new, empty output directory}"
PY=${PYTHON:-python3}
B=${BLENDER:-blender}
N=${THREADS:-8}
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT=$($PY -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$1")
export PYTHONDONTWRITEBYTECODE=1
"$PY" -c 'import numpy, OpenEXR; from PIL import Image, features; assert features.check("webp"), "Pillow needs lossless WebP"'
"$PY" "$HERE/render_set.py" --out "$OUT" --threads "$N" --blender "$B"
export BLENDER_USER_RESOURCES="$OUT/isolated-config" BLENDER_USER_CONFIG="$OUT/isolated-config" XDG_CONFIG_HOME="$OUT/isolated-config" XDG_CACHE_HOME="$OUT/cache" TMPDIR="$OUT/tmp"
"$B" -b --factory-startup --disable-autoexec --offline-mode -t "$N" "$OUT/scenes/front-modest.blend" --python-exit-code 1 --python "$HERE/check_geometry.py" -- --regions "$HERE/regions.json" --out "$OUT/geometry.json"
"$PY" "$HERE/measure_skin.py" --run "$OUT" --out "$OUT/report"
# A wrong beauty file must fail the optical check, not merely the repeat-hash test.
if "$PY" "$HERE/measure_skin.py" --run "$OUT" --challenge > "$OUT/logs/wrong-file-check.txt" 2>&1; then
    printf '%s\n' 'Wrong-file control unexpectedly passed.' >&2; exit 1
fi
"$PY" -c 'from pathlib import Path; import sys; t=Path(sys.argv[1]).read_text(); assert "AssertionError: rear thin-ear signal absent:" in t; print("PASS: intentionally swapped beauty failed the thin-ear gate.")' "$OUT/logs/wrong-file-check.txt"
printf '%s\n' "Evidence: $OUT/report"
