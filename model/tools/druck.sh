#!/bin/sh
# Druckdateien für den Bambu Lab P2S (0,4-mm-Düse, "0.20mm Standard @BBL P2S", Textured PEI) mit der Kommandozeile
# von Bambu Studio und den Bambu-Systemprofilen. Ausführen in model/: sh tools/druck.sh
# (vorher: cad run src/gehaeuse.py && cad run tools/export_druck.py)
#   druck/1_wanne_blende_P2S.gcode.3mf   Filament 1: PLA Matte Kohlschwarz
#   druck/2_schale_P2S.gcode.3mf         Filament 1: PLA Basic Sonnenblumen-Gelb, Filament 2: PLA Matte Elfenbeinweiß
set -e
BAMBU=${BAMBU:-$HOME/tools/bambu/squashfs-root}
P=$(mktemp -d)
python3 tools/bambu_presets.py "$BAMBU/resources/profiles/BBL" "$P" "Bambu Lab P2S 0.4 nozzle" "0.20mm Standard @BBL P2S" \
  "Bambu PLA Matte @BBL P2S" "Bambu PLA Basic @BBL P2S" >/dev/null
python3 - "$P" <<'PY'
import json, sys
p = sys.argv[1]
for src, dst, col in (('Matte', 'schwarz', '#000000'), ('Basic', 'gelb', '#FEC600'), ('Matte', 'weiss', '#FFFFFF')):
    d = json.load(open(f'{p}/filament_Bambu_PLA_{src}_BBL_P2S.json'))
    d['filament_colour'] = [col] * len(d.get('filament_colour', [1]) or [1])
    json.dump(d, open(f'{p}/{dst}.json', 'w'), indent=1)
pr = json.load(open(f'{p}/process_0.20mm_Standard_BBL_P2S.json'))
pr['enable_support'] = '0'      # Brücken reichen (Fenster, Senkungen); die Schale liegt mit der Oberseite auf dem Bett
pr['wall_loops'] = '3'          # festere Schraubdome und Wände
json.dump(pr, open(f'{p}/process.json', 'w'), indent=1)
PY
OUT=$(pwd)/druck
run() {  # $1 Ausgabe, $2 Filamente, $3 Filament-IDs, $4 zusätzliche Optionen, dann STLs
  out=$1; fil=$2; ids=$3; opt=$4; shift 4
  rm -rf "$OUT/tmp"; mkdir -p "$OUT/tmp"
  env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 LD_LIBRARY_PATH="$BAMBU/bin" xvfb-run -s "-screen 0 1280x1024x24" -a "$BAMBU/bin/bambu-studio" "$@" $opt --load-filament-ids "$ids" \
    --load-settings "$P/machine_Bambu_Lab_P2S_0.4_nozzle.json;$P/process.json" --load-filaments "$fil" \
    --curr-bed-type "Textured PEI Plate" --slice 0 --outputdir "$OUT/tmp" --export-3mf "$out" >"$OUT/tmp/log.txt" 2>&1 || true
  if [ -f "$OUT/tmp/$out" ]; then mv "$OUT/tmp/$out" "$OUT/"; echo "ok $out"; else echo "FEHLER $out"; tail -3 "$OUT/tmp/log.txt"; cat "$OUT/tmp/result.json"; fi
  rm -rf "$OUT/tmp"
}
run 1_wanne_blende_P2S.gcode.3mf "$P/schwarz.json" "1,1" "--arrange 1" druck/stl/wanne.stl druck/stl/blende.stl
run 2_schale_P2S.gcode.3mf "$P/gelb.json;$P/weiss.json" "1,2,1" "--assemble --arrange 1" \
  druck/stl/schale.stl druck/stl/einleger.stl druck/stl/kappen.stl
rm -rf "$P"
