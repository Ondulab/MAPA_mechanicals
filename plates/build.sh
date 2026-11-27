#!/bin/bash
# Regenerates the MAPA plate: artwork, KiCad board, DRC, fabrication files, renders.
# Requirements: KiCad 10 (/Applications/KiCad), potrace (brew), Python 3 + Pillow.
set -euo pipefail
cd "$(dirname "$0")"

KICAD=/Applications/KiCad/KiCad.app/Contents
CLI="$KICAD/MacOS/kicad-cli"
KPY="$KICAD/Frameworks/Python.framework/Versions/Current/bin/python3"
PCB=mapa_plate.kicad_pcb

echo "1/5 artwork"
python3 artwork.py
python3 -c "from PIL import Image; Image.open('artwork/engraving.png').convert('1').save('artwork/engraving.pbm')"

echo "2/5 KiCad board"
"$KPY" build_board.py 2>&1 | grep -v "create wxApp" || true

echo "3/5 DRC"
mkdir -p fabrication renders
"$CLI" pcb drc --severity-all --exit-code-violations -o fabrication/drc.rpt "$PCB" >/dev/null \
    && echo "   DRC: no violations" \
    || { echo "   DRC: violations, see fabrication/drc.rpt"; grep '^\[' fabrication/drc.rpt | sort | uniq -c; }

echo "4/5 fabrication (Gerbers + drill)"
rm -rf fabrication/gerber && mkdir -p fabrication/gerber
# layers and options: those stored in the board (File > Plot)
"$CLI" pcb export gerbers --board-plot-params -o fabrication/gerber/ "$PCB" >/dev/null
"$CLI" pcb export drill --format excellon --excellon-separate-th -o fabrication/gerber/ "$PCB" >/dev/null
rm -f fabrication/mapa_plate_gerber.zip; (cd fabrication/gerber && zip -q -r ../mapa_plate_gerber.zip .)
"$CLI" pcb export pdf -l F.SilkS,Edge.Cuts --mode-single -o fabrication/drawing_top.pdf "$PCB" >/dev/null 2>&1 || true

echo "5/5 renders"
for side in top bottom; do
    "$CLI" pcb render --side $side --use-board-stackup-colors --quality high -w 1400 -h 1250 \
        --background opaque -o renders/$side.png "$PCB" >/dev/null
done
"$CLI" pcb render --use-board-stackup-colors --quality high -w 1600 -h 1100 --perspective \
    --rotate "-40,0,25" --zoom 0.85 --background opaque -o renders/perspective.png "$PCB" >/dev/null
echo "done: $PCB, fabrication/mapa_plate_gerber.zip, renders/"
