"""Kosmetik Hauptplatine: schräge Leiterstücke auf 0/45/90 Grad bringen, ohne die Verbindungen zu ändern.

1. Pad->Via-Stiche (Via hängt nur an diesem Stich, führt zu den Ebenen): Via so verschieben, dass der Stich in einer
   der 8 Richtungen liegt (gleiche oder etwas andere Länge).
2. Übrige schräge Stücke (meist durch kleine Via-Verschiebungen aus dfm_fix.py): in eine Gerade und ein 45-Grad-Stück
   teilen, Knick am einen oder anderen Ende.
Jeder Kandidat wird mit Neufüllung der Flächen (KiCad 10 aus Docker) und DRC geprüft; was Befunde bringt, wird
zurückgenommen und der nächste Kandidat versucht. Schreibt die Datei als Text (Format bleibt KiCad 10).

Ausführen im Ordner pcb: cad run tools/stiche_ausrichten.py
"""
import json
import math
import os
import re
import subprocess
import uuid

from cad import kicad_pcb
from cad.kicad_pcb import inside

BOARD = 'hauptplatine/hauptplatine.kicad_pcb'
TOL = 1.0          # Grad Abweichung, ab der ein Stück als schräg gilt
REFILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zonen_fuellen.py')


def ang_off(a, e):
    g = math.degrees(math.atan2(e[1] - a[1], e[0] - a[0])) % 45
    return min(g, 45 - g)


def fmt(v):
    return f'{round(v, 6):.6f}'.rstrip('0').rstrip('.')


b = kicad_pcb.read(BOARD)
pads = [(p, p.polygon) for part in b.parts for p in part.pads]
vias = {v.selector.split(':')[1]: v for v in b.vias}
vkey = {(round(v.at[0], 3), round(v.at[1], 3), v.net): k for k, v in vias.items()}
ends = {}
for t in b.tracks:
    for q in (t.points[0], t.points[-1]):
        ends.setdefault((round(q[0], 3), round(q[1], 3), t.net), []).append(t)


def on_pad(q, net):
    return any(p.net == net and inside(q, poly) for p, poly in pads)


def pad_gap(q, r=0.3):
    """Kleinster Abstand Via-Kante (Mitte q, Radius r) zu irgendeinem Pad, auch des eigenen Netzes (dfm_fix.py)."""
    best = 9.0
    for p, poly in pads:
        if abs(p.at[0] - q[0]) > 4 or abs(p.at[1] - q[1]) > 4:
            continue
        if inside(q, poly):
            return -r
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            t = 0 if L2 == 0 else max(0, min(1, ((q[0] - x1) * dx + (q[1] - y1) * dy) / L2))
            best = min(best, math.hypot(q[0] - x1 - t * dx, q[1] - y1 - t * dy) - r)
    return best


VIA_PAD = 0.2   # wie dfm_fix.py


jobs = []   # je Job: Liste von Kandidaten; Kandidat = (via-uuid|None, neue via-Pos, seg-uuid, neue Punktliste)
for t in b.tracks:
    a, e = t.points[0], t.points[-1]
    L = math.dist(a, e)
    if L < 0.1 or ang_off(a, e) <= TOL or t.arc:
        continue
    sid = t.selector.split(':')[1]
    cands = []
    for pad_end, via_end in ((a, e), (e, a)):
        vk = vkey.get((round(via_end[0], 3), round(via_end[1], 3), t.net))
        if vk and on_pad(pad_end, t.net) and len(ends[(round(via_end[0], 3), round(via_end[1], 3), t.net)]) == 1:
            cur = math.atan2(via_end[1] - pad_end[1], via_end[0] - pad_end[0])
            dirs = sorted((abs((math.radians(45 * k) - cur + math.pi) % (2 * math.pi) - math.pi), math.radians(45 * k))
                          for k in range(8))[:3]
            need = min(VIA_PAD, pad_gap(via_end) - 0.001)     # nicht näher ans Pad als bisher bzw. 0,2 mm
            for _, d in dirs:
                for ln in (L, L + 0.15, max(L - 0.15, 0.55), L + 0.3, L + 0.45, L + 0.6):
                    nv = (pad_end[0] + ln * math.cos(d), pad_end[1] + ln * math.sin(d))
                    if pad_gap(nv) >= need:
                        cands.append(('move', vk, nv, sid, [pad_end, nv]))
            break
    if not cands:   # auch Via-Stiche ohne passenden Platz: Knick statt Via verschieben
        dx, dy = e[0] - a[0], e[1] - a[1]
        m = min(abs(dx), abs(dy))
        diag = (math.copysign(m, dx), math.copysign(m, dy))
        straight = (dx - diag[0], dy - diag[1])
        k1 = (a[0] + straight[0], a[1] + straight[1])      # gerade, dann 45 Grad
        k2 = (a[0] + diag[0], a[1] + diag[1])              # 45 Grad, dann gerade
        cands = [('split', None, 'k1', sid, None), ('split', None, 'k2', sid, None)]
    jobs.append(cands)
print('schräge Stücke:', len(jobs), '- davon Via-Stiche:', sum(1 for j in jobs if j[0][0] == 'move'))

SEG = re.compile(r'\n\t\(segment\n(?:\t\t.*\n)*?\t\)')
VIA = re.compile(r'\n\t\(via\n(?:\t\t.*\n)*?\t\)')


def exact(blk, key):
    return tuple(float(v) for v in re.search(rf'\({key} ([^)]*)\)', blk).group(1).split())


def apply(src, cand):
    kind, vk, nv, sid, pts = cand
    new_ids = []
    m = [x for x in SEG.finditer(src) if sid in x.group(0)][0]
    blk = m.group(0)
    a, e = exact(blk, 'start'), exact(blk, 'end')   # Datei-Koordinaten, nicht die gerundeten aus read()
    if kind == 'split':
        dx, dy = e[0] - a[0], e[1] - a[1]
        mm = min(abs(dx), abs(dy))
        diag = (math.copysign(mm, dx), math.copysign(mm, dy))
        k = (e[0] - diag[0], e[1] - diag[1]) if nv == 'k1' else (a[0] + diag[0], a[1] + diag[1])
        pts = [a, k, e]
    else:
        pe = a if math.dist(a, pts[0]) < math.dist(e, pts[0]) else e
        pts = [pe, pts[1]]
    segs = []
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        uid = sid if i == 0 else str(uuid.uuid4())
        new_ids.append(uid)
        s = re.sub(r'\(start [^)]*\)', f'(start {fmt(p[0])} {fmt(p[1])})', blk)
        s = re.sub(r'\(end [^)]*\)', f'(end {fmt(q[0])} {fmt(q[1])})', s)
        segs.append(s.replace(sid, uid))
    src = src[:m.start()] + ''.join(segs) + src[m.end():]
    if kind == 'move':
        m = [x for x in VIA.finditer(src) if vk in x.group(0)][0]
        blk = re.sub(r'\(at [^)]*\)', f'(at {fmt(nv[0])} {fmt(nv[1])})', m.group(0))
        src = src[:m.start()] + blk + src[m.end():]
        new_ids.append(vk)
    return src, new_ids


def check():
    subprocess.run(['docker', 'run', '--rm', '-u', f'{os.getuid()}:{os.getgid()}', '-e', 'HOME=/tmp', '-v',
                    f'{os.getcwd()}:/p', '-v', f'{os.path.dirname(REFILL)}:/t', '-w', '/p', 'kicad/kicad:10.0',
                    'python3', '/t/zonen_fuellen.py', BOARD], check=True, capture_output=True)
    r = subprocess.run(['cad', 'kicad_pcb', 'drc', BOARD, '--json'], capture_output=True, text=True)
    d = json.loads(r.stdout)
    return [f for f in d['findings'] if f['code'] not in ('lib_footprint_mismatch', 'silk_edge_clearance')]


orig = open(BOARD).read()
base = check()
assert not base, f'DRC vorher nicht sauber: {base[:3]}'
idx = [0] * len(jobs)
done = [False] * len(jobs)
src = open(BOARD).read()
for rnd in range(14):
    trial, owner = src, {}
    for j, cands in enumerate(jobs):
        if done[j] or idx[j] >= len(cands):
            continue
        trial, ids = apply(trial, cands[idx[j]])
        for i in ids:
            owner[i] = j
    if not owner:
        break
    open(BOARD, 'w').write(trial)
    bad = set()
    for f in check():
        for it in f['items']:
            if it.get('uuid') in owner:
                bad.add(owner[it['uuid']])
        if not any(it.get('uuid') in owner for it in f['items']):
            bad.update(set(owner.values()))   # Befund ohne Zuordnung: Runde verwerfen
    good = set(owner.values()) - bad
    # gute Kandidaten übernehmen (auf den bisherigen Stand anwenden, damit schlechte nicht drinbleiben)
    for j in sorted(good):
        src, _ = apply(src, jobs[j][idx[j]])
        done[j] = True
    for j in bad:
        idx[j] += 1
    open(BOARD, 'w').write(src)
    print(f'Runde {rnd + 1}: {len(good)} übernommen, {len(bad)} weiter')
open(BOARD, 'w').write(src)
rest = check()
print('ausgerichtet:', sum(done), 'von', len(jobs), '- DRC-Befunde:', len(rest))
