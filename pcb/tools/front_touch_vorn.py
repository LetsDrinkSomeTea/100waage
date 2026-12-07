"""Front-Platine nach dem Review Rev. 2: Netzliste einlesen (Touchmodule vorn, H1/H2 entfallen), Bauteile nach
front_layout.P setzen, neu routen. Der Router kennt keine Sperrflächen: vorübergehender Zaun aus netzlosen Leitungen
um die Sensorflächen der Module und die Antennen-Sperrfläche; die Sperrfläche selbst kommt danach als Zone dazu.
Im Ordner pcb/frontplatine: cad run ../tools/front_touch_vorn.py <netzliste.net>"""
import os, sys
from cad import kicad_pcb
from cad.kicad import route
from kicode.board_types import Track
from kicode.geometry import Angle, Vector2
from kicode.proto.board.board_types_pb2 import BoardLayer
from kicode.util.units import from_mm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import front_layout as L  # noqa: E402

BOARD = 'frontplatine.kicad_pcb'


def rect(x0, y0, x1, y1):
    out = []
    for layer in (BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu):
        for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            t = Track(); t.start = Vector2.from_xy_mm(ax, ay); t.end = Vector2.from_xy_mm(bx, by)
            t.width = from_mm(0.13); t.layer = layer; out.append(t)
    return out


with kicad_pcb.edit(BOARD) as b:
    print(b.import_netlist(sys.argv[1]))
    fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    want = {'F': BoardLayer.BL_F_Cu, 'B': BoardLayer.BL_B_Cu}
    flip = [fps[k] for k, v in L.P.items() if fps[k].layer != want[v[3]]]
    if flip:
        b.flip_items(flip)
        fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    for k, (x, y, d, _) in L.P.items():
        fps[k].position = Vector2.from_xy_mm(x, y)
        fps[k].orientation = Angle.from_degrees(d)
    b.update_items([fps[k] for k in L.P])
    print('Footprints:', sorted(fps))
    b.remove_items(list(b.get_tracks()) + list(b.get_vias()))
    fence = []
    for ref in ('J3', 'J4'):
        x, y = L.P[ref][:2]
        fence += rect(x - 5.3, y + 2.7, x + 5.3, min(y + 12.5, L.BOARD[3] - 0.2))   # Sensorfläche unter der Stiftreihe
    k = L.ANTENNA_KEEPOUT
    fence += rect(k[0] + 0.1, k[1] + 0.1, k[2], k[3] - 0.1)
    b.create_items(fence)
    r = route(b, [{"net": "TOUCH_L", "width": 0.3}, {"net": "TOUCH_R", "width": 0.3}, "SDA", "SCL", {"net": "GND", "width": 0.4}, {"net": "+3V3", "width": 0.4}],
              layers={"F.Cu": 1, "B.Cu": 1}, via_cost=3)
    print("\n".join(r.human_lines()))
    b.remove_items([t for t in b.get_tracks() if not t.net or not t.net.name])
