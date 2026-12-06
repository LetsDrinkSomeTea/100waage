"""Kupferflächen der Hauptplatine: In1 = GND-Ebene, In2 = +3V3-Ebene, außen GND-Füllung.
Ausführen im Ordner pcb/hauptplatine: cad run ../tools/zones_haupt.py  (wiederholbar)
"""
from cad import kicad_pcb
from kicode.board_types import Zone
from kicode.geometry import PolygonWithHoles, PolyLine, PolyLineNode, Vector2
from kicode.proto.board.board_types_pb2 import BoardLayer
from kicode.util.units import from_mm

BOARD = 'hauptplatine.kicad_pcb'
X0, Y0, X1, Y1 = 99.5, 99.5, 185.5, 160.5   # Fläche wird von KiCad an der Kontur beschnitten
WANT = [('GND_In1', 'GND', BoardLayer.BL_In1_Cu, 1), ('3V3_In2', '+3V3', BoardLayer.BL_In2_Cu, 1),
        ('GND_F', 'GND', BoardLayer.BL_F_Cu, 0), ('GND_B', 'GND', BoardLayer.BL_B_Cu, 0)]

with kicad_pcb.edit(BOARD) as b:
    old = [z for z in b.get_zones() if z.name in {w[0] for w in WANT}]
    if old:
        b.remove_items(old)
    nets = {n.name: n for n in b.get_nets()}
    new = []
    for name, net, layer, prio in WANT:
        z = Zone()
        z.name = name
        z.layers = [layer]
        z.net = nets[net]
        z.priority = prio
        z.clearance = from_mm(0.25)
        z.min_thickness = from_mm(0.25)
        line = PolyLine()
        for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)):
            line.append(PolyLineNode.from_point(Vector2.from_xy_mm(x, y)))
        line.closed = True
        o = PolygonWithHoles(); o.outline = line
        z.outline = o
        new.append(z)
    b.create_items(new)
    b.refill_zones()
    print('Zonen:', [(z.name, z.net.name if z.net else '-') for z in b.get_zones()])
