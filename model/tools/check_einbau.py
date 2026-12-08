"""Prüft den Einbauweg der Platinen (Rev. 3: versetzt einsetzen, nach links schieben) mit den echten Platinen-Modellen: in jeder Lage des Weges das
Volumen, das ein Bauteil mit der Wanne teilt. Ausführen im Ordner model: cad run tools/check_einbau.py"""
import sys
sys.path.insert(0, "src")
import build123d as bd
from cad import xbf
import gehaeuse_rev3 as g

tub = g.wanne_body()
kids = [bd.Pos(0, 0, g.BOARD_Z) * c for c in xbf.read("platinen/hauptplatine.xbf").children]
floc = bd.Location(bd.Plane(origin=(85.0, 0.0, 18.0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)))
kids += [floc * c for c in xbf.read("platinen/frontplatine.xbf").children]
kids += g.stand_ins()[1:]
kids = [k for k in kids if k.solids()]
# Hindernisse innerhalb des Innenraums (Boden-Aufbauten): Boxen für den Vorfilter
obst = [(g.CELL[0] - 0.6, g.CELL[0] + 26.1, g.CELL[2] - 0.1, g.CELL[3] + 0.1, g.CELL_Z0)]
obst += [(x - 3, x + 3, y - 3, y + 3, g.BOARD_Z) for x, y in g.HOLES_M25 + [(40.0, -53.0), (60.0, -6.0), (8.0, -45.0), (45.0, -40.0)]]
FX0, FX1, FY0, FY1 = g.IN_X[0] + 0.05, g.IN_X[1] - 0.05, g.IN_Y[0] + 0.05, g.IN_Y[1] - 0.05


def needs(b):
    if b.min.Z > g.TUB_TOP + 0.01:
        return False
    if not (FX0 < b.min.X and b.max.X < FX1 and FY0 < b.min.Y and b.max.Y < FY1 and b.min.Z > 0.05):
        return True     # berührt Wand- oder Bodenbereich
    return any(b.min.X < x1 and b.max.X > x0 and b.min.Y < y1 and b.max.Y > y0 and b.min.Z < z1 for x0, x1, y0, y1, z1 in obst)


def check(loc, name):
    worst = []
    for c in kids:
        pc = loc * c
        if not needs(pc.bounding_box()):
            continue
        r = pc & tub
        v = r.volume if r is not None else 0
        if v > 1e-3:
            worst.append((round(v, 3), c.label))
    print(f"{name:>16}: {'frei' if not worst else sorted(worst, reverse=True)[:5]}", flush=True)
    return not worst


ok = True
for lift in (20, 6, 2, 0):
    ok &= check(g.pose(g.SLIDE, lift), f"rechts +{lift} mm")
steps = int(round(g.SLIDE / 0.5))
for i in range(steps + 1):          # von SLIDE bis genau 0 (Endlage)
    dx = g.SLIDE * (1 - i / steps)
    ok &= check(g.pose(dx), f"schieben {dx:.2f}")
bad = check(g.pose(0, 6), "Gegenprobe senkrecht")   # ohne Versatz von oben: muss an Schalter/USB scheitern
print("Einbauweg", "OK" if ok else "KOLLISION", "| Gegenprobe:", "erkannt" if not bad else "NICHT erkannt", flush=True)
