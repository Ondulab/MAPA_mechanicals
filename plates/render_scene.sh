#!/bin/bash
# Renders of the assembled bird (Blender, Cycles): renders/scene*.png
#   ./render_scene.sh          final render (a few minutes)
#   ./render_scene.sh preview  small quick render
# Requirements: KiCad 10, Blender (brew install --cask blender). Run ./build.sh first.
set -euo pipefail
cd "$(dirname "$0")"
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
"$CLI" pcb export glb --include-silkscreen --include-soldermask -f -o "$TMP/plate.glb" mapa_plate.kicad_pcb >/dev/null 2>&1
blender -b --python scene/blender_scene.py -- "$TMP/plate.glb" "$PWD/renders" ${1:-} 2>&1 \
    | grep -E "wrote|Error|Traceback|GPU" || true
