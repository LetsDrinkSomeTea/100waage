"""Setzt die Bauteile der Hauptplatine nach haupt_layout.P (Seite F/B, Lage, Drehung).

Ausführen im Ordner pcb/hauptplatine: cad run ../tools/place_haupt.py
Prüfen ohne KiCad: python3 ../tools/check_layout.py
"""
import os
import sys
from copy import deepcopy

from cad import kicad_pcb
from kicode.board_types import Zone
from kicode.geometry import Angle, Vector2
from kicode.proto.board.board_types_pb2 import BoardLayer

BOARD = "hauptplatine.kicad_pcb"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from haupt_layout import P  # noqa: E402


def place(fp, x, y, deg):
    zones = [item for item in fp.definition.items if isinstance(item, Zone)]
    outlines = [deepcopy(z.proto.outline) for z in zones]
    fp.position = Vector2.from_xy_mm(x, y)
    fp.orientation = Angle.from_degrees(deg)
    for z, o in zip(zones, outlines):
        z.proto.outline.CopyFrom(o)


with kicad_pcb.edit(BOARD) as b:
    fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    missing = set(fps) - set(P)
    if missing:
        print('ohne Platz:', sorted(missing))
    want = {'F': BoardLayer.BL_F_Cu, 'B': BoardLayer.BL_B_Cu}
    to_flip = [fps[r] for r, v in P.items() if r in fps and fps[r].layer != want[v[3]]]
    if to_flip:
        b.flip_items(to_flip)
        fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    upd = []
    for r, (x, y, deg, side) in P.items():
        if r in fps:
            place(fps[r], x, y, deg)
            upd.append(fps[r])
    b.update_items(upd)
