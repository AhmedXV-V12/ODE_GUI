#!/usr/bin/env bash
# Build ODE_GUI into one Linux ELF file with Nuitka (same way as ODE's
# tools/build-elf.sh).
#
#   bash tools/build-elf.sh [name]
#
# Result: build/<name>.bin (default name: ode-gui) - one executable that
# carries Python, pygame, ODE.py with its fonts, mouse pointer and themes,
# and the ode_gui package with its logo, themes and app list.
# Check it without a screen:
#   SDL_VIDEODRIVER=dummy build/ode-gui.bin --frames 60 --window 1280x800
#
# Needs: python3 with pygame + nuitka + zstandard (pip install -r
# requirements-build.txt), gcc and patchelf (apt install gcc patchelf).
# PYTHON=/path/to/python picks the interpreter, OUT_DIR the output folder.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="${1:-ode-gui}"
OUT="${OUT_DIR:-$ROOT/build}"
PY="${PYTHON:-python3}"
VENDOR="$ROOT/vendor"

DATA=()
for d in fonts mouse themes; do
    [ -d "$VENDOR/$d" ] && DATA+=("--include-data-dir=$VENDOR/$d=$d")
done

PYTHONPATH="$ROOT/src:$VENDOR${PYTHONPATH:+:$PYTHONPATH}" "$PY" -m nuitka \
    --onefile \
    --assume-yes-for-downloads \
    --include-module=ODE \
    --include-package=ode_gui \
    --include-package-data=ode_gui \
    "${DATA[@]}" \
    --output-dir="$OUT" \
    --output-filename="$NAME.bin" \
    --remove-output \
    "$ROOT/run.py"

echo "built: $OUT/$NAME.bin"
