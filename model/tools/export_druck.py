"""STL-Dateien der Druckteile in Druckausrichtung (Ausführen in model/: cad run tools/export_druck.py)."""
import os, sys
import build123d as bd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from gehaeuse import wanne, blende_druck, schale_druck, kappen  # noqa: E402

OUT = 'druck/stl'
def leaves(s):
    ch = list(getattr(s, 'children', []) or [])
    return [x for c in ch for x in leaves(c)] if ch else [s]

for m, names in ((wanne, None), (blende_druck, None), (schale_druck, None), (kappen, None)):
    for part in leaves(m().shape):
        if part.label == 'kappen':           # neben die Schale (gleicher Auftrag, zusammengefügt)
            part = bd.Pos(100, -20, 0) * part
        p = f'{OUT}/{part.label}.stl'
        bd.export_stl(part, p, tolerance=0.01, angular_tolerance=0.1)
        bb = part.bounding_box()
        print(p, round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1), 'z0', round(bb.min.Z, 2))
