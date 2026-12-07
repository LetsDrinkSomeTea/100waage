"""Anbindung der SMD-Pads an die Ebenen: jedes GND-Pad bekommt ein Via zur GND-Ebene (In1), jedes
+3V3-Pad eins zur 3V3-Ebene (In2), mit kurzer Stichleitung. Sucht den nächsten freien Platz außerhalb des
Bauteils (Abstand zu fremden Pads, Löchern, Kante, Antennenbereich, anderen Vias). Wiederholbar: Pads, die
schon ein Via ihres Netzes daneben haben, bleiben, wie sie sind.

Ausführen im Ordner pcb/hauptplatine: cad run ../tools/fanout_haupt.py [--dry]
"""
import math
import sys

from cad import kicad_pcb
from kicode.board_types import Track, Via
from kicode.geometry import Vector2
from kicode.proto.board.board_types_pb2 import BoardLayer
from kicode.util.units import from_mm

BOARD = 'hauptplatine.kicad_pcb'
NETS = ('GND', '+3V3')
VIA_D, VIA_DRILL = 0.6, 0.3
CLEAR = 0.22          # Kupferabstand (Netzklasse Power 0,2 + Reserve)
STUB_W = 0.4
EDGE = 0.5
ANTENNA = (178.9, 100.0, 185.0, 115.1)   # Antennen-Freiraum des ESP32-C3-MINI-1 (alle Lagen)
CELL_HOLES = []                           # Montagelöcher kommen über b.holes
DRY = '--dry' in sys.argv


def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def inside(p, poly):
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def poly_dist(p, poly):
    if inside(p, poly):
        return 0.0
    return min(seg_dist(p, a, b) for a, b in zip(poly, poly[1:] + poly[:1]))


def seg_seg_dist(a, b, c, d):
    return min(seg_dist(a, c, d), seg_dist(b, c, d), seg_dist(c, a, b), seg_dist(d, a, b))


def seg_poly_dist(a, b, poly):
    if inside(a, poly) or inside(b, poly):
        return 0.0
    return min(seg_seg_dist(a, b, c, d) for c, d in zip(poly, poly[1:] + poly[:1]))


r = kicad_pcb.read(BOARD)
pads = [p for p in r.pads if p.polygon]
outline = list(r.outline[0]) if isinstance(r.outline[0][0], tuple) else list(r.outline)
edges = []
for ring in r.outline:
    pts = list(ring)
    edges += list(zip(pts, pts[1:] + pts[:1]))
holes = [(h.at, h.drill / 2 if hasattr(h, 'drill') and h.drill else 1.35) for h in r.holes]
vias = [(v.at, v.net) for v in r.vias]
tracks = [((tuple(t.points[0]), tuple(t.points[-1])), t.width, t.net) for t in r.tracks if not t.arc]
centers = {p.part: r.resolve(p.part).at for p in pads}


def free(v, pad, stub_from):
    x, y = v
    if ANTENNA[0] <= x <= ANTENNA[2] and ANTENNA[1] <= y <= ANTENNA[3]:
        return False
    if min(seg_dist(v, a, b) for a, b in edges) < EDGE + VIA_D / 2:
        return False
    for c, rad in holes:
        if math.hypot(x - c[0], y - c[1]) < rad + VIA_D / 2 + 0.3:
            return False
    for c, _ in vias:
        if math.hypot(x - c[0], y - c[1]) < VIA_D + 0.3:
            return False
    for (a, b), w, net in tracks:
        if net != pad.net and seg_dist(v, a, b) < w / 2 + VIA_D / 2 + CLEAR:
            return False
    for q in pads:
        if q is pad:
            continue
        if q.net == pad.net and q.part == pad.part:
            if poly_dist(v, q.polygon) < VIA_D / 2 + 0.05:
                return False
            continue
        if q.net == pad.net:
            continue
        if poly_dist(v, q.polygon) < VIA_D / 2 + CLEAR:
            return False
        if seg_poly_dist(stub_from, v, q.polygon) < STUB_W / 2 + CLEAR:
            return False
    return True


def has_via(pad):
    """Pad ist schon angebunden: Via im Pad oder eine Leitung seines Netzes beginnt im Pad."""
    for c, net in vias:
        if net == pad.net and inside(c, pad.polygon):
            return True
    for (a, b), w, net in tracks:
        if net == pad.net and (inside(a, pad.polygon) or inside(b, pad.polygon)):
            return True
    return False


todo = []
for pad in pads:
    if pad.net not in NETS or pad.drill or pad.side != 'top':
        continue
    # Bauteile mit durchkontaktiertem Pad gleichen Netzes (TP4056-EP mit Thermal-Vias) brauchen nichts
    if any(q.part == pad.part and q.net == pad.net and q.drill for q in pads):
        continue
    if has_via(pad):
        continue
    xs = [p[0] for p in pad.polygon]; ys = [p[1] for p in pad.polygon]
    area = (max(xs) - min(xs)) * (max(ys) - min(ys))
    if area > 3.0:   # große Massefläche (Modul-Mittelpad): Via ins Pad
        todo.append((pad, pad.at, None)); vias.append((pad.at, pad.net)); continue
    cx, cy = centers[pad.part]
    out = math.atan2(pad.at[1] - cy, pad.at[0] - cx) if (pad.at[0], pad.at[1]) != (cx, cy) else 0
    best = None
    for k in range(24):
        ang = out + math.radians(15 * ((k + 1) // 2) * (1 if k % 2 else -1))
        # Abstand Pad-Mitte -> Padrand in dieser Richtung
        d0 = 0
        while inside((pad.at[0] + d0 * math.cos(ang), pad.at[1] + d0 * math.sin(ang)), pad.polygon) and d0 < 5:
            d0 += 0.05
        for i in range(30):
            d = d0 + VIA_D / 2 + 0.15 + 0.1 * i
            v = (round(pad.at[0] + d * math.cos(ang), 3), round(pad.at[1] + d * math.sin(ang), 3))
            edge_pt = (pad.at[0] + d0 * math.cos(ang), pad.at[1] + d0 * math.sin(ang))
            if free(v, pad, edge_pt):
                cost = d - d0 + 0.4 * abs((ang - out + math.pi) % (2 * math.pi) - math.pi)
                if best is None or cost < best[0]:
                    best = (cost, v)
                break
    if best is None:
        print('kein Platz:', pad.part, pad.number, pad.net)
        continue
    todo.append((pad, best[1], pad.at)); vias.append((best[1], pad.net))

print(len(todo), 'Vias')
if DRY:
    for pad, v, _ in todo:
        print(pad.part, pad.number, pad.net, v)
    sys.exit()

with kicad_pcb.edit(BOARD) as b:
    nets = {n.name: n for n in b.get_nets()}
    items = []
    for pad, v, frm in todo:
        via = Via()
        via.position = Vector2.from_xy_mm(*v)
        via.diameter = from_mm(VIA_D)
        via.drill_diameter = from_mm(VIA_DRILL)
        via.net = nets[pad.net]
        items.append(via)
        if frm is not None:
            t = Track()
            t.start = Vector2.from_xy_mm(*frm)
            t.end = Vector2.from_xy_mm(*v)
            t.width = from_mm(STUB_W)
            t.layer = BoardLayer.BL_F_Cu
            t.net = nets[pad.net]
            items.append(t)
    b.create_items(items)
    b.refill_zones()
