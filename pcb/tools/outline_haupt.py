"""Schreibt Kontur und Aussparung (Edge.Cuts) der Hauptplatine aus haupt_layout.py in die .kicad_pcb (Textersetzung)."""
import math, os, re, sys, uuid
sys.path.insert(0, os.path.dirname(__file__))
import haupt_layout as L

def f(v): return ('%.4f' % v).rstrip('0').rstrip('.')
def item(kind, pts):
    body = ''.join('\t\t(%s %s %s)\n' % (k, f(x), f(y)) for k, (x, y) in pts)
    return ('\t(%s\n%s\t\t(stroke\n\t\t\t(width 0.05)\n\t\t\t(type default)\n\t\t)\n\t\t(layer "Edge.Cuts")\n'
            '\t\t(uuid "%s")\n\t)\n') % (kind, body, uuid.uuid4())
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

p = sys.argv[1]
t = open(p).read()
# alte Edge.Cuts-Grafik entfernen (nur Top-Level gr_line/gr_arc/gr_rect)
pat = re.compile(r'\t\((?:gr_line|gr_arc|gr_rect)\n(?:\t\t.*\n)*?\t\t\(layer "Edge\.Cuts"\)\n(?:\t\t.*\n)*?\t\)\n')
t, n = pat.subn('', t)
new = rrect(*L.BOARD, L.CORNER) + rrect(*L.CUTOUT, L.CUTOUT_R)
i = t.rindex('\t(embedded_fonts')
t = t[:i] + new + t[i:]
open(p, 'w').write(t)
print('entfernt', n, 'neu', new.count('(layer'))
