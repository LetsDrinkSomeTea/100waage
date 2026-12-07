"""Kupferflächen einer Platine neu füllen und speichern (KiCad 10 aus Docker):
docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/p -w /p kicad/kicad:10.0 python3 tools/zonen_fuellen.py BOARD
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
