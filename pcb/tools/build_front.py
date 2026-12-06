"""Front-Platine anlegen/aktualisieren: Netzliste einlesen, Kontur schreiben, Bauteile nach front_layout.P setzen.
Im Ordner pcb/frontplatine: cad run ../tools/build_front.py <netzliste.net>
"""
import math, os, re, sys, uuid
from cad import kicad_pcb
from kicode.geometry import Angle, Vector2
from kicode.proto.board.board_types_pb2 import BoardLayer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_layout as L  # noqa: E402

BOARD = 'frontplatine.kicad_pcb'
NET = sys.argv[1]

with kicad_pcb.edit(BOARD) as b:
    r = b.import_netlist(NET)
    fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    want = {'F': BoardLayer.BL_F_Cu, 'B': BoardLayer.BL_B_Cu}
    flip = [fps[k] for k, v in L.P.items() if k in fps and fps[k].layer != want[v[3]]]
    if flip:
        b.flip_items(flip)
        fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    for k, (x, y, d, _) in L.P.items():
        fps[k].position = Vector2.from_xy_mm(x, y)
        fps[k].orientation = Angle.from_degrees(d)
    b.update_items([fps[k] for k in L.P if k in fps])
    print('Footprints:', len(fps), 'ohne Platz:', sorted(set(fps) - set(L.P)))

# Kontur (Textersetzung, wiederholbar)
def f(v): return ('%.4f' % v).rstrip('0').rstrip('.')
def item(kind, pts):
    body = ''.join('\t\t(%s %s %s)\n' % (k, f(x), f(y)) for k, (x, y) in pts)
    return ('\t(%s\n%s\t\t(stroke\n\t\t\t(width 0.05)\n\t\t\t(type default)\n\t\t)\n\t\t(layer "Edge.Cuts")\n'
            '\t\t(uuid "%s")\n\t)\n') % (kind, body, uuid.uuid4())
x0, y0, x1, y1 = L.BOARD; r = L.CORNER; k = r * (1 - math.sqrt(0.5))
new = ''.join([
    item('gr_line', [('start', (x0 + r, y0)), ('end', (x1 - r, y0))]),
    item('gr_arc', [('start', (x1 - r, y0)), ('mid', (x1 - k, y0 + k)), ('end', (x1, y0 + r))]),
    item('gr_line', [('start', (x1, y0 + r)), ('end', (x1, y1 - r))]),
    item('gr_arc', [('start', (x1, y1 - r)), ('mid', (x1 - k, y1 - k)), ('end', (x1 - r, y1))]),
    item('gr_line', [('start', (x1 - r, y1)), ('end', (x0 + r, y1))]),
    item('gr_arc', [('start', (x0 + r, y1)), ('mid', (x0 + k, y1 - k)), ('end', (x0, y1 - r))]),
    item('gr_line', [('start', (x0, y1 - r)), ('end', (x0, y0 + r))]),
    item('gr_arc', [('start', (x0, y0 + r)), ('mid', (x0 + k, y0 + k)), ('end', (x0 + r, y0))])])
t = open(BOARD).read()
t = re.sub(r'\t\((?:gr_line|gr_arc|gr_rect)\n(?:\t\t.*\n)*?\t\t\(layer "Edge\.Cuts"\)\n(?:\t\t.*\n)*?\t\)\n', '', t)
i = t.rindex('\t(embedded_fonts')
open(BOARD, 'w').write(t[:i] + new + t[i:])
print('Kontur', L.BOARD)
