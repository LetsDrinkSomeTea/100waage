"""Schreibt Kontur, Aussparung (Edge.Cuts), Umriss der Wägezelle (Dwgs.User) und die Sperrfläche
für Bauteile unter der Zelle aus haupt_layout.py in die .kicad_pcb (Textersetzung, wiederholbar)."""
import math, os, re, sys, uuid
sys.path.insert(0, os.path.dirname(__file__))
import haupt_layout as L

def f(v): return ('%.4f' % v).rstrip('0').rstrip('.')
def item(kind, pts, layer='Edge.Cuts', extra=''):
    body = ''.join('\t\t(%s %s %s)\n' % (k, f(x), f(y)) for k, (x, y) in pts)
    w = 0.05 if layer == 'Edge.Cuts' else 0.15
    return ('\t(%s\n%s%s\t\t(stroke\n\t\t\t(width %s)\n\t\t\t(type default)\n\t\t)\n\t\t(layer "%s")\n'
            '\t\t(uuid "%s")\n\t)\n') % (kind, body, extra, w, layer, uuid.uuid4())
def rrect(x0, y0, x1, y1, r):
    out = []
    k = r * (1 - math.sqrt(0.5))
    out.append(item('gr_line', [('start', (x0 + r, y0)), ('end', (x1 - r, y0))]))
    out.append(item('gr_arc', [('start', (x1 - r, y0)), ('mid', (x1 - k, y0 + k)), ('end', (x1, y0 + r))]))
    out.append(item('gr_line', [('start', (x1, y0 + r)), ('end', (x1, y1 - r))]))
    out.append(item('gr_arc', [('start', (x1, y1 - r)), ('mid', (x1 - k, y1 - k)), ('end', (x1 - r, y1))]))
    out.append(item('gr_line', [('start', (x1 - r, y1)), ('end', (x0 + r, y1))]))
    out.append(item('gr_arc', [('start', (x0 + r, y1)), ('mid', (x0 + k, y1 - k)), ('end', (x0, y1 - r))]))
    out.append(item('gr_line', [('start', (x0, y1 - r)), ('end', (x0, y0 + r))]))
    out.append(item('gr_arc', [('start', (x0, y0 + r)), ('mid', (x0 + k, y0 + k)), ('end', (x0 + r, y0))]))
    return ''.join(out)

def outline():
    """Außenkontur; liegt die Aussparung an der linken Kante, wird sie Teil der Kontur (U nach links offen)."""
    x0, y0, x1, y1 = L.BOARD
    cx0, cy0, cx1, cy1 = L.CUTOUT
    if cx0 > x0:
        return rrect(*L.BOARD, L.CORNER) + rrect(*L.CUTOUT, L.CUTOUT_R)
    r, q = L.CORNER, L.CUTOUT_R
    k, kq = r * (1 - math.sqrt(0.5)), q * math.sqrt(0.5)
    o = [item('gr_line', [('start', (x0 + r, y0)), ('end', (x1 - r, y0))]),
         item('gr_arc', [('start', (x1 - r, y0)), ('mid', (x1 - k, y0 + k)), ('end', (x1, y0 + r))]),
         item('gr_line', [('start', (x1, y0 + r)), ('end', (x1, y1 - r))]),
         item('gr_arc', [('start', (x1, y1 - r)), ('mid', (x1 - k, y1 - k)), ('end', (x1 - r, y1))]),
         item('gr_line', [('start', (x1 - r, y1)), ('end', (x0 + r, y1))]),
         item('gr_arc', [('start', (x0 + r, y1)), ('mid', (x0 + k, y1 - k)), ('end', (x0, y1 - r))]),
         item('gr_line', [('start', (x0, y1 - r)), ('end', (x0, cy1))]),
         item('gr_line', [('start', (x0, cy1)), ('end', (cx1 - q, cy1))]),
         item('gr_arc', [('start', (cx1 - q, cy1)), ('mid', (cx1 - q + kq, cy1 - q + kq)), ('end', (cx1, cy1 - q))]),
         item('gr_line', [('start', (cx1, cy1 - q)), ('end', (cx1, cy0 + q))]),
         item('gr_arc', [('start', (cx1, cy0 + q)), ('mid', (cx1 - q + kq, cy0 + q - kq)), ('end', (cx1 - q, cy0))]),
         item('gr_line', [('start', (cx1 - q, cy0)), ('end', (x0, cy0))]),
         item('gr_line', [('start', (x0, cy0)), ('end', (x0, y0 + r))]),
         item('gr_arc', [('start', (x0, y0 + r)), ('mid', (x0 + k, y0 + k)), ('end', (x0 + r, y0))])]
    return ''.join(o)


p = sys.argv[1]
t = open(p).read()
# alte Edge.Cuts-Grafik entfernen (nur Top-Level gr_line/gr_arc/gr_rect)
pat = re.compile(r'\t\((?:gr_line|gr_arc|gr_rect|gr_circle)\n(?:\t\t.*\n)*?\t\t\(layer "(?:Edge\.Cuts|Dwgs\.User)"\)\n(?:\t\t.*\n)*?\t\)\n')
t, n = pat.subn('', t)
zpat = re.compile(r'\t\(zone\n(?:\t\t.*\n)*?\t\t\(name "Waegezelle"\)\n(?:\t\t.*\n)*?\t\)\n')
t, nz = zpat.subn('', t)
x0, y0, x1, y1 = L.CELL
new = outline()
new += item('gr_rect', [('start', (x0, y0)), ('end', (x1, y1))], 'Dwgs.User', '\t\t(fill no)\n')
for hx, hy in L.CELL_HOLES:
    new += item('gr_circle', [('center', (hx, hy)), ('end', (hx + 1.5, hy))], 'Dwgs.User', '\t\t(fill no)\n')
pts = ''.join('(xy %s %s) ' % (f(a), f(b)) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
new += ('\t(zone\n\t\t(net 0)\n\t\t(net_name "")\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(uuid "%s")\n'
        '\t\t(name "Waegezelle")\n\t\t(hatch edge 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n'
        '\t\t(min_thickness 0.25)\n\t\t(filled_areas_thickness no)\n'
        '\t\t(keepout\n\t\t\t(tracks allowed)\n\t\t\t(vias allowed)\n\t\t\t(pads not_allowed)\n'
        '\t\t\t(copperpour allowed)\n\t\t\t(footprints not_allowed)\n\t\t)\n'
        '\t\t(fill\n\t\t\t(thermal_gap 0.5)\n\t\t\t(thermal_bridge_width 0.5)\n\t\t)\n'
        '\t\t(polygon\n\t\t\t(pts\n\t\t\t\t%s\n\t\t\t)\n\t\t)\n\t)\n') % (uuid.uuid4(), pts.strip())
i = t.rindex('\t(embedded_fonts')
t = t[:i] + new + t[i:]
open(p, 'w').write(t)
print('entfernt', n, nz, 'neu', new.count('(layer'))
