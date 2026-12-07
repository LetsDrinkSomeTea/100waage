"""Touch-Module J3/J4 nach front_layout.P setzen, ihre Keepouts (Sensorfläche) mitziehen, Front-Platine neu routen.
Der Router kennt keine Sperrflächen: vorübergehender Zaun aus netzlosen Leitungen um die Sensorflächen.
Im Ordner pcb/frontplatine: cad run ../tools/front_touch_quer.py"""
import os, sys
from cad import kicad_pcb
from cad.kicad import route
from kicode.board_types import Track, Zone
from kicode.geometry import Angle, Vector2, PolyLine, PolyLineNode, PolygonWithHoles
from kicode.proto.board.board_types_pb2 import BoardLayer
from kicode.util.units import from_mm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import front_layout as L  # noqa: E402

BOARD = 'frontplatine.kicad_pcb'


def module_rect(ref):
    x, y, d, _ = L.P[ref]
    return (x - 1.5, y - 5.5, x + 12.5, y + 5.5) if d == 270 else (x - 12.5, y - 5.5, x + 1.5, y + 5.5)


with kicad_pcb.edit(BOARD) as b:
    fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    for ref in ('J3', 'J4'):
        x, y, d, _ = L.P[ref]
        fp = fps[ref]
        fp.position = Vector2.from_xy_mm(x, y)
        fp.orientation = Angle.from_degrees(d)
        x0, y0, x1, y1 = module_rect(ref)
        for z in [i for i in fp.definition.items if isinstance(i, Zone)]:
            pl = PolyLine()
            for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                pl.append(PolyLineNode.from_point(Vector2.from_xy_mm(px, py)))
            pl.closed = True
            pw = PolygonWithHoles(); pw.outline = pl
            z.proto.outline.ClearField('polygons')
            z.proto.outline.polygons.append(pw.proto)
    b.update_items([fps['J3'], fps['J4']])
    b.remove_items(list(b.get_tracks()) + list(b.get_vias()))
    fence = []
    for ref in ('J3', 'J4'):
        x0, y0, x1, y1 = module_rect(ref)
        x0 += 0.4; x1 -= 0.4                       # Stiftreihe außen bleibt erreichbar
        if L.P[ref][2] == 270: x0 = L.P[ref][0] + 1.5
        else: x1 = L.P[ref][0] - 1.5
        for layer in (BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu):
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                t = Track(); t.start = Vector2.from_xy_mm(ax, ay); t.end = Vector2.from_xy_mm(bx, by)
                t.width = from_mm(0.13); t.layer = layer; fence.append(t)
    b.create_items(fence)
    r = route(b, [{"net": "GND", "width": 0.4}, {"net": "+3V3", "width": 0.4}, "SDA", "SCL", "TOUCH_L", "TOUCH_R"],
              layers={"F.Cu": 1, "B.Cu": 1}, via_cost=3)
    print("\n".join(r.human_lines()))
    b.remove_items([t for t in b.get_tracks() if not t.net or not t.net.name])
r = kicad_pcb.read(BOARD)
for p in r.pads:
    if p.part in ('J3', 'J4'): print(p.part, p.number, p.at)
