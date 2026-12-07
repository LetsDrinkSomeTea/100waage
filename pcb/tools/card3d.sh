#!/bin/sh
# 3D-Ansicht beider Platinen (zusammengesteckt) als Werkbank-Card. Aus pcb/: sh tools/card3d.sh [Card-Nummer]
# Lage der Front-Platine aus front_layout.py: x_front = 285 - x_haupt, Höhe 0,5-18 mm (Hauptplatine 3,0-4,6 mm),
# Rückseite bündig mit der Vorderkante der Hauptplatine (y = 100) -> Drehung 90,0,180, Verschiebung 285,115,98.4 mm.
set -e
cd "$(dirname "$0")/.."
M=${KICAD3D:-$HOME/.cache/kicad3d}       # KiCad-Standardmodelle + ESP32 (README.txt dort)
T=$(mktemp -d)
for b in hauptplatine frontplatine; do
  cad run kicad-cli pcb export glb -f --subst-models --include-tracks --include-pads --include-silkscreen \
    --include-soldermask -D KICAD10_3DMODEL_DIR="$M" -D KICAD8_3RD_PARTY="$M/3rdparty" -o "$T/$b.glb" "$b/$b.kicad_pcb" \
    | grep -E "Could not|not found" || true
done
# Link in den cad-Editor (startet ihn bei Bedarf)
CAD=$(~/work/werkbank/cad-viewer hauptplatine/hauptplatine.kicad_pcb | sed -n 2p | tr -d ' ')
~/work/werkbank/card3d ${1:+--card "$1"} ${CAD:+--cad "$CAD"} --title "3D Hauptplatine mit Front-Platine" --front 180 \
  --note "Front-Platine an der Vorderkante eingesteckt (Lage aus front_layout.py, Rückseite bündig angenommen). Ohne 3D-Modell: SW2, J6 sowie alles auf der Front-Platine (OLED, TTP223, SMD-Stiftleiste). USB-C und SOIC-8 sind ähnliche Ersatzmodelle." \
  "$T/hauptplatine.glb@Hauptplatine" "$T/frontplatine.glb@Front-Platine:285,115,98.4:90,0,180"
rm -rf "$T"
