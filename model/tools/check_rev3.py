"""Rev. 3: Überschneidungen der Gehäuseteile mit Zelle, Front-Bauteilen und untereinander (exakt).
Ausführen im Ordner model: cad run tools/check_rev3.py"""
import sys
sys.path.insert(0, "src")
import build123d as bd
import gehaeuse_rev3 as g

w, d, t = g.wanne_body(), g.deckel_body(), g.auflage_body()
cell, oled, t1, t2, hebel = g.stand_ins()
pairs = [("wanne", w, "zelle", cell), ("deckel", d, "zelle", cell), ("deckel", d, "auflage", t), ("wanne", w, "deckel", d),
         ("wanne", w, "ttp223_1", t1), ("wanne", w, "ttp223_2", t2), ("wanne", w, "oled", oled), ("wanne", w, "hebel", hebel)]
ok = True
for a, sa, b, sb in pairs:
    r = sa & sb
    v = r.volume if r is not None else 0.0
    ok &= v < 1e-3
    print(f"{a:7s} - {b:9s}: {v:.4f} mm3")
# Abstände, die die Funktion tragen
print("Deckel liegt auf der Zelle:", round(g.LID_Z0 - g.CELL_Z1, 3), "mm (0 = Kontakt)")
print("Überlastweg Deckel -> Wand:", round(g.LID_Z0 - g.TUB_TOP, 3), "mm")
print("Unterkopf M4 bis Auflage:", round(g.LID_Z1 - g.POCKET_D - (g.LID_Z1 - g.POCKET_D - g.HEAD_H - 0.1) - g.HEAD_H, 3), "mm Luft")
print("Gewindelänge M4x6 in der Zelle:", round(6 - (g.LID_Z1 - g.POCKET_D - g.HEAD_H - 0.1 - g.CELL_Z1), 2), "mm")
x_out = g.OUT_X[0]
print("Hebel steht außen vor:", round(x_out - (-g.LEVER[0]), 2), "mm")
print("RESULT", "OK" if ok else "UEBERSCHNEIDUNG")
