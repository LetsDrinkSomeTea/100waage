#!/bin/sh
# Fertigungsdaten für JLCPCB (Platine + Schablone) mit dem stabilen KiCad 10 aus Docker.
# Ausführen im Ordner pcb: sh tools/fertigung.sh  ->  fertigung/<platine>-gerber.zip, -bom.csv, -pos.csv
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
  (cd fertigung/$b && rm -f ../$b-gerber.zip && zip -q ../$b-gerber.zip *)
  rm -rf fertigung/$b
done
ls -l fertigung
