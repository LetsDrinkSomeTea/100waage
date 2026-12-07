"""Bestückungsdruck: Gruppennummern neben jedem Bauteil, Titel und Hinweise auf der Rückseite.

Ausführen im Ordner pcb (KiCad 10 aus Docker), wiederholbar:
  docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/p -w /p kicad/kicad:10.0 \
      python3 tools/silk.py hauptplatine/hauptplatine.kicad_pcb

- Jedes Bauteil bekommt auf dem Silkscreen seiner Seite die Nummer seiner Teilegruppe (gleicher Wert und gleiche
  Bauform = gleiche Zahl), möglichst nah am Bauteil, ohne Pads, Löcher, Kante, Bauteilkonturen und andere Beschriftung
  zu berühren. Die Zuordnung steht im Bestückungszettel fertigung/<board>-bestueckung.md. Referenzen liegen auf Fab.
- Rückseite: Titel, Zusatztexte aus EXTRA und Pin-Beschriftung aus PINS.
  Die erzeugten Texte stehen mit UUID in <board>.silk.txt und werden bei jedem Lauf ersetzt.
"""
import math
import os
import re
import sys
from collections import defaultdict

import pcbnew

mm, MM = pcbnew.ToMM, pcbnew.FromMM
NCOL = 3                             # Spalten für Texte auf der Rückseite
NUM_H = 1.0                          # Höhe der Gruppennummern
NUM_W_MIN = 0.7                      # schmalste Zeichenbreite, wenn sonst kein Platz (Höhe bleibt 1,0)
H, W, T = 1.0, 0.9, 0.15             # Texthöhe, -breite, Strichstärke (JLC Standard: >= 1,0 / 0,15)
PAD_GAP, SILK_GAP, EDGE_GAP, HOLE_GAP = 0.15, 0.12, 0.3, 0.3

path = sys.argv[1]
board_name = os.path.basename(path).replace('.kicad_pcb', '')
mark = path.replace('.kicad_pcb', '.silk.txt')


def strip_old():
    """Frühere Skript-Texte vor dem Laden aus der Datei nehmen (Entfernen über die API bricht SWIG)."""
    if not os.path.exists(mark):
        return
    ids = set(open(mark).read().split())
    src = open(path).read()
    out, i = [], 0
    while True:
        j = src.find('\n\t(gr_text ', i)
        if j < 0:
            out.append(src[i:])
            break
        k, depth, q = j + 2, 0, False
        while True:                         # passende Klammer, Strings beachten
            ch = src[k]
            if q:
                if ch == '\\':
                    k += 1
                elif ch == '"':
                    q = False
            elif ch == '"':
                q = True
            elif ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    break
            k += 1
        block = src[j:k + 1]
        out.append(src[i:j])
        if not any(u in block for u in ids):
            out.append(block)
        i = k + 1
    open(path, 'w').write(''.join(out))


strip_old()
b = pcbnew.LoadBoard(path)
FS, BS = pcbnew.F_SilkS, pcbnew.B_SilkS
FC, BC = pcbnew.F_Cu, pcbnew.B_Cu
fps = list(b.GetFootprints())
created = []

edge = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(edge, True)
edge_chain = edge.Outline(0)
holes_in_edge = [edge.Hole(0, i) for i in range(edge.HoleCount(0))]

pads = [p for fp in fps for p in fp.Pads()]


def static_obstacles(silk):
    cu = FC if silk == FS else BC
    obs = []   # (shape, gap)
    for p in pads:
        if p.IsOnLayer(cu):
            obs.append((p.GetEffectiveShape(cu), PAD_GAP))
        if p.HasHole():
            obs.append((p.GetEffectiveHoleShape(), HOLE_GAP))
    for fp in fps:
        for g in fp.GraphicalItems():
            if g.GetLayer() == silk and g.Type() == pcbnew.PCB_SHAPE_T:
                obs.append((g.GetEffectiveShape(silk), SILK_GAP))
    for d in b.GetDrawings():
        if d.GetLayer() == silk:
            obs.append((d.GetEffectiveShape(silk), SILK_GAP))
    return obs


def courtyards(silk):
    cy = pcbnew.F_CrtYd if silk == FS else pcbnew.B_CrtYd
    out = []
    for fp in fps:
        c = fp.GetCourtyard(cy)
        if c.OutlineCount():
            out.append((fp, c))
    return out


def rect_of(item):
    bb = item.GetBoundingBox()
    return pcbnew.SHAPE_RECT(bb), bb


def free(item, obs, placed, cys, own=None, allow_own_cy=False, ignore_cy=False):
    r, bb = rect_of(item)
    # innerhalb der Kontur, Abstand zur Kante (Punkte entlang des Rechtecks)
    l, t_, rr, bo = bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()
    n = max(2, int((rr - l) / MM(0.3)))
    pts = [pcbnew.VECTOR2I(int(l + (rr - l) * i / n), y) for i in range(n + 1) for y in (t_, bo)]
    pts += [pcbnew.VECTOR2I(l, int((t_ + bo) / 2)), pcbnew.VECTOR2I(rr, int((t_ + bo) / 2))]
    for pt in pts:
        if not edge.Contains(pt):
            return False
        for ch in [edge_chain] + holes_in_edge:
            if ch.SquaredDistance(pt, True) < MM(EDGE_GAP) ** 2:
                return False
    for s, gap in obs:
        if s.Collide(r, MM(gap)):
            return False
    for s in placed:
        if s.Collide(r, MM(SILK_GAP)):
            return False
    for fp, c in ([(f, c) for f, c in cys if c.Area() > MM(5) ** 2] if ignore_cy else cys):  # große Teile immer sperren
        if fp is own and allow_own_cy:
            continue
        poly = pcbnew.SHAPE_POLY_SET(c)
        rp = pcbnew.SHAPE_POLY_SET()
        rp.NewOutline()
        for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()),
                     (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())):
            rp.Append(x, y)
        poly.BooleanIntersection(rp)
        if poly.OutlineCount() and poly.Area() > MM(0.05) ** 2:
            return False
    return True


def style(t, silk):
    t.SetLayer(silk)
    t.SetTextSize(pcbnew.VECTOR2I(MM(W), MM(H)))
    t.SetTextThickness(MM(T))
    t.SetMirrored(silk == BS)
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetKeepUpright(True)


# --- 1. Gruppennummern: gleiche Teile (Wert + Bauform) tragen dieselbe Zahl
def natkey(r):
    m = re.match(r'([A-Z]+)(\d+)', r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)


def num_value(v):
    """'4k7', '8.2K', '100nF', '1uF' -> Zahl zum Sortieren."""
    m = re.match(r'^(\d+)(?:[.,](\d+))?\s*([pnumkKMR]?)(\d*)', v)
    if not m:
        return float('inf')
    mult = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'K': 1e3, 'M': 1e6, 'R': 1, '': 1}[m.group(3)]
    frac = m.group(2) or m.group(4) or ''
    return float(f'{m.group(1)}.{frac or 0}') * mult


KIND = ['R', 'C', 'FB', 'D', 'Q', 'U', 'BZ', 'SW', 'J', 'BT']


def kind(r):
    k = natkey(r)[0]
    return KIND.index(k) if k in KIND else len(KIND)


groups = defaultdict(list)
for fp in fps:
    r = fp.GetReference()
    if r.startswith(('H', 'TP', 'JP')) or fp.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_BOM:
        continue
    groups[(fp.GetValue(), str(fp.GetFPID().GetLibItemName()))].append(fp)
order = sorted(groups, key=lambda k: (kind(groups[k][0].GetReference()), num_value(k[0]), k))
number = {}
legend = []
if len(order) < 2:   # nichts zu verwechseln (Front-Platine: nur gesteckte Module)
    order = []
for n, key in enumerate(order, 1):
    refs = sorted((fp.GetReference() for fp in groups[key]), key=natkey)
    lcsc = groups[key][0].GetFieldText('LCSC') if groups[key][0].HasField('LCSC') else ''
    legend.append((n, key[0], key[1], refs, lcsc))
    for fp in groups[key]:
        number[fp.GetReference()] = n

report = []
for silk, cu in ((FS, FC), (BS, BC)):
    obs = static_obstacles(silk)
    cys = courtyards(silk)
    placed = []
    todo = [fp for fp in fps if fp.GetLayer() == cu]
    for fp in todo:                       # Referenzen nur noch auf Fab (iBOM, Zeichnung)
        fp.Reference().SetLayer(pcbnew.F_Fab if silk == FS else pcbnew.B_Fab)
    todo = [fp for fp in todo if fp.GetReference() in number]
    todo.sort(key=lambda fp: -fp.GetBoundingBox(False).GetArea())   # große Teile zuerst
    for fp in todo:
        ref = pcbnew.PCB_TEXT(b)
        ref.SetText(str(number[fp.GetReference()]))
        style(ref, silk)
        ref.SetTextSize(pcbnew.VECTOR2I(MM(NUM_H * 0.9), MM(NUM_H)))
        c = fp.GetBoundingBox(False)  # ohne Texte
        cx, cy = c.GetCenter().x, c.GetCenter().y
        hw, hh = c.GetWidth() / 2, c.GetHeight() / 2
        best = None
        for allow_own, ignore in ((False, False), (True, False), (False, True)):
            cands = []
            ref.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
            ref.SetPosition(pcbnew.VECTOR2I(int(cx), int(cy)))
            tb = ref.GetBoundingBox()
            tw, th = tb.GetWidth() / 2, tb.GetHeight() / 2
            for gap in [MM(g) for g in ((0.1, 0.25, 0.4) if ignore else (0.1, 0.25, 0.4, 0.6, 0.85, 1.1))]:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                    for slide in (0, -0.3, 0.3, -0.6, 0.6):
                        x = cx + dx * (hw + tw + gap) + (slide * MM(1) if dx == 0 else 0)
                        y = cy + dy * (hh + th + gap) + (slide * MM(1) if dy == 0 else 0)
                        if allow_own:
                            x, y = cx + slide * MM(1) * (dx != 0), cy + slide * MM(1) * (dy != 0)
                        cands.append((math.hypot(x - cx, y - cy), int(x), int(y)))
            for dist, x, y in sorted(cands):
                ref.SetPosition(pcbnew.VECTOR2I(x, y))
                if free(ref, obs, placed, cys, fp, allow_own, ignore):
                    best = (x, y)
                    break
            if best:
                break
        for w in (NUM_H * 0.9, NUM_W_MIN):   # Stufe 4: Raster bis 3 mm, fremde Bauteilflächen erlaubt, notfalls schmaler
            if best:
                break
            ref.SetTextSize(pcbnew.VECTOR2I(MM(w), MM(NUM_H)))
            grid = sorted(((math.hypot(gx, gy), gx, gy) for gx in range(-12, 13) for gy in range(-12, 13)))
            for _, gx, gy in grid:
                x, y = int(cx + gx * MM(0.25)), int(cy + gy * MM(0.25))
                ref.SetPosition(pcbnew.VECTOR2I(x, y))
                if free(ref, obs, placed, cys, fp, True, True):
                    best = (x, y)
                    break
        if best:
            ref.SetPosition(pcbnew.VECTOR2I(*best))
            b.Add(ref)
            created.append(ref.m_Uuid.AsString())
            placed.append(rect_of(ref)[0])
        else:
            report.append(fp.GetReference())
    if silk == FS:
        front_placed = placed

print(f'Gruppennummern: {len(number) - len(report)} von {len(number)} Bauteilen, {len(order)} Gruppen')
if report:
    print('kein Platz:', ' '.join(sorted(report, key=natkey)))

# Bestückungszettel
sheet = os.path.join(os.path.dirname(path), '..', 'fertigung', f'{board_name}-bestueckung.md')
if not legend and os.path.exists(sheet):
    os.remove(sheet)
if legend:
    write_sheet = True
else:
    write_sheet = False
os.makedirs(os.path.join(os.path.dirname(path), '..', 'fertigung'), exist_ok=True)
with open(sheet if write_sheet else os.devnull, 'w') as f:
    f.write(f'# Bestückungszettel {board_name.capitalize()}\n\n'
            'Die Zahl neben jedem Bauteil auf dem Bestückungsdruck ist die Nummer der Teilegruppe:\n'
            'gleiche Teile (Wert und Bauform) haben dieselbe Zahl. Erzeugt von `tools/silk.py`.\n\n'
            '| Nr. | Wert | Bauform | Stück | Referenzen | LCSC |\n| --: | --- | --- | --: | --- | --- |\n')
    for n, val, fpname, refs, lcsc in legend:
        f.write(f'| {n} | {val} | {fpname} | {len(refs)} | {" ".join(refs)} | {lcsc} |\n')
    if report:
        f.write(f'\nOhne Zahl auf der Platine (kein Platz): {" ".join(sorted(report, key=natkey))}\n')

# --- 2. Rückseite: Titel und Hinweise
EXTRA = {
    'hauptplatine': ['JP1 offen: HX711 10/s, gebrückt: 80/s'],
    'frontplatine': [],
}
TITLE = {'hauptplatine': '100waage Hauptplatine Rev. 2', 'frontplatine': '100waage Front Rev. 2'}[board_name]
lines = [TITLE] + EXTRA.get(board_name, [])

obs_b = static_obstacles(BS)
cys_b = courtyards(BS)
placed_b = []
bb = b.GetBoardEdgesBoundingBox()
step = MM(H * 1.5)
# Rückseite wird gespiegelt gelesen: Spalte 1 liegt rechts (in Draufsicht), Texte bündig an ihrer rechten Kante
cols = [bb.GetRight() - MM(1.5) - i * (bb.GetWidth() - MM(3)) / NCOL for i in range(NCOL)]
col, y = 0, bb.GetTop() + MM(1.5)
missing = []
for i, s in enumerate(lines):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    style(t, BS)
    if i == 0:
        t.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2)))
        t.SetTextThickness(MM(0.2))
    ok = False
    while col < NCOL and not ok:
        t.SetPosition(pcbnew.VECTOR2I(int(cols[col]), int(y)))
        tb = t.GetBoundingBox()
        t.Move(pcbnew.VECTOR2I(int(cols[col]) - tb.GetRight(), int(y) - tb.GetTop()))
        if free(t, obs_b, placed_b, cys_b):
            ok = True
        else:
            y += MM(0.25)
            if y > bb.GetBottom() - MM(1.5):
                col, y = col + 1, bb.GetTop() + MM(1.5)
    if ok:
        b.Add(t)
        placed_b.append(rect_of(t)[0])
        created.append(t.m_Uuid.AsString())
        y = t.GetBoundingBox().GetBottom() + step - MM(H)
    else:
        missing.append(s)
if missing:
    print('Rückseite, kein Platz für:', missing)
print(f'Rückseite: {len(lines) - len(missing)} Zeilen')

# --- 3. Pin-Beschriftung (auf der Rückseite neben THT-Pins, auf der Vorderseite neben SMD-Pins)
PINS = {
    'hauptplatine': {'J6': {'1': 'A+ grün', '2': 'A- weiß', '3': 'E- schwarz', '4': 'E+ rot'}},
    'frontplatine': {},
}
for refname, labels in PINS.get(board_name, {}).items():
    fp = b.FindFootprintByReference(refname)
    todo = [p for p in fp.Pads() if p.GetNumber() in labels]
    silk = BS if todo[0].HasHole() else (FS if fp.GetLayer() == FC else BS)
    obs = obs_b if silk == BS else static_obstacles(FS)
    pl = placed_b if silk == BS else front_placed
    done = None
    for d in (1.2, 1.6, 2.0, 2.5):          # alle Pins auf dieselbe Seite
        for sx in (1, -1):
            texts, extra = [], []
            for p in todo:
                t = pcbnew.PCB_TEXT(b)
                t.SetText(labels[p.GetNumber()])
                style(t, silk)
                t.SetPosition(p.GetPosition())
                tb = t.GetBoundingBox()
                edge_x = p.GetPosition().x + sx * MM(d)
                t.Move(pcbnew.VECTOR2I(int(edge_x - (tb.GetLeft() if sx > 0 else tb.GetRight())), 0))
                if not free(t, obs, pl + extra, []):
                    break
                texts.append(t)
                extra.append(rect_of(t)[0])
            if len(texts) == len(todo):
                done = texts
                break
        if done:
            break
    if not done:   # keine gemeinsame Seite: jeder Pin für sich
        done, extra = [], []
        for p in todo:
            t = pcbnew.PCB_TEXT(b)
            t.SetText(labels[p.GetNumber()])
            style(t, silk)
            for d in (1.2, 1.6, 2.0, 2.5):
                hit = False
                for sx in (1, -1):
                    t.SetPosition(p.GetPosition())
                    tb = t.GetBoundingBox()
                    edge_x = p.GetPosition().x + sx * MM(d)
                    t.Move(pcbnew.VECTOR2I(int(edge_x - (tb.GetLeft() if sx > 0 else tb.GetRight())), 0))
                    if free(t, obs, pl + extra, []):
                        hit = True
                        break
                if hit:
                    done.append(t)
                    extra.append(rect_of(t)[0])
                    break
            else:
                print('Pin-Beschriftung ohne Platz:', refname, p.GetNumber())
    for t in done:
        b.Add(t)
        pl.append(rect_of(t)[0])
        created.append(t.m_Uuid.AsString())

with open(mark, 'w') as f:
    f.write('\n'.join(created) + '\n')
b.Save(path)
