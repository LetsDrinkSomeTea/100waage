#!/bin/sh
# Fertigungsdaten für JLCPCB (Platine + Schablone) mit dem stabilen KiCad 10 aus Docker.
# Ausführen im Ordner pcb: sh tools/fertigung.sh  ->  fertigung/<platine>-gerber.zip, hauptplatine-pos.csv,
# Stücklisten <platine>/<platine>_bom.csv (Grundlage für tools/einkauf.py) und STEP für das Gehäuse (model/platinen)
set -e
K="docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/p -w /p kicad/kicad:10.0 kicad-cli"
mkdir -p fertigung
for b in hauptplatine frontplatine; do
  if [ $b = hauptplatine ]; then L=F.Cu,In1.Cu,In2.Cu,B.Cu; else L=F.Cu,B.Cu; fi
  rm -rf fertigung/$b; mkdir -p fertigung/$b
  $K pcb export gerbers --layers $L,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
     --subtract-soldermask --no-x2 --use-drill-file-origin -o fertigung/$b/ $b/$b.kicad_pcb
  $K pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-separate-th \
     --generate-map --map-format gerberx2 -o fertigung/$b/ $b/$b.kicad_pcb
  [ $b = hauptplatine ] && $K pcb export pos --side front --format csv --units mm -o fertigung/$b-pos.csv $b/$b.kicad_pcb
  $K sch export bom --fields 'Reference,Value,Footprint,LCSC,${QUANTITY},${DNP}' --labels 'Referenz,Wert,Footprint,LCSC,Anzahl,DNP' \
     --group-by 'Value,Footprint,LCSC' --ref-range-delimiter '' -o $b/${b}_bom.csv $b/$b.kicad_sch
  docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD/..:/p -v $HOME/.cache/kicad3d:/k3d -w /p kicad/kicad:10.0 kicad-cli \
     pcb export step --force --user-origin 100x100mm --subst-models -D KICAD10_3DMODEL_DIR=/k3d -D KICAD8_3RD_PARTY=/k3d/3rdparty \
     -o model/platinen/$b.step pcb/$b/$b.kicad_pcb >/dev/null
  (cd fertigung/$b && rm -f ../$b-gerber.zip && zip -q ../$b-gerber.zip *)
  rm -rf fertigung/$b
done
ls -l fertigung
