"""Prüft die Platzierung aus haupt_layout.py gegen Courtyards, Kontur, Aussparung und Zellen-Höhenregel."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import load, findall, find
import haupt_layout as L

def cy_box(fp):
    xs, ys = [], []
    for g in fp:
        if isinstance(g, list) and g and str(g[0]).startswith('fp_'):
            l = find(g, 'layer')
            if not l or 'CrtYd' not in str(l[1]): continue
            if str(g[0]) == 'fp_circle':
                c, e = find(g, 'center'), find(g, 'end')
                r = math.hypot(float(e[1]) - float(c[1]), float(e[2]) - float(c[2]))
                xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]; continue
            for k in ('start', 'end', 'center', 'mid'):
                e = find(g, k)
                if e: xs.append(float(e[1])); ys.append(float(e[2]))
            pts = find(g, 'pts')
            if pts:
                for xy in findall(pts, 'xy'): xs.append(float(xy[1])); ys.append(float(xy[2]))
    return min(xs), min(ys), max(xs), max(ys)

def place_box(box, x, y, deg):
    a = math.radians(deg); c, s = round(math.cos(a), 6), round(math.sin(a), 6)
    pts = [(px * c + py * s + x, -px * s + py * c + y) for px in (box[0], box[2]) for py in (box[1], box[3])]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

def ov(a, b, m=0.0):
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m

pcb = load(sys.argv[1] if len(sys.argv) > 1 else "hauptplatine.kicad_pcb")
boxes = {}
for fp in findall(pcb, 'footprint'):
    ref = [p[2] for p in findall(fp, 'property') if p[1] == 'Reference'][0]
    if ref not in L.P: print('fehlt in P:', ref); continue
    x, y, d, _ = L.P[ref]
    boxes[ref] = place_box(cy_box(fp), x, y, d)
bad = 0
refs = sorted(boxes)
for i, a in enumerate(refs):
    for b in refs[i + 1:]:
        if ov(boxes[a], boxes[b]): print('Überlappung', a, b); bad += 1
x0, y0, x1, y1 = L.BOARD
for r, bx in boxes.items():
    if r == 'J5': continue  # USB-Buchse ragt bewusst über die Kante
    if bx[0] < x0 or bx[1] < y0 or bx[2] > x1 or bx[3] > y1: print('über Kante', r, ['%.1f' % v for v in bx]); bad += 1
    if ov(bx, L.CUTOUT, 0.3): print('in Aussparung', r); bad += 1
    if r in L.TALL and ov(bx, L.CELL): print('zu hoch unter der Zelle', r); bad += 1
print('Probleme:', bad)
