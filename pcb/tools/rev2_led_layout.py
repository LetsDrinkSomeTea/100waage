"""Layout zum Schaltplan-Umbau rev2_led_vsys.py (WS2812 aus VSW): Netzliste einlesen, neue Teile (Q7, R29-R31,
U8, C21) und R19 nach haupt_layout.P setzen, Leitungen der geänderten Netze entfernen. Danach:
fanout_haupt.py (Vias der neuen GND/+3V3-Pads), route_haupt.py led, DRC.

Ausführen im Ordner pcb/hauptplatine: cad run ../tools/rev2_led_layout.py
"""
import os
import sys

from cad import kicad_pcb, kicad_sch
from kicode.geometry import Angle, Vector2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haupt_layout as L  # noqa: E402

BOARD = 'hauptplatine.kicad_pcb'
NEW = ('Q7', 'R29', 'R30', 'R31', 'U8', 'C21', 'R19')
RIP = {'LED_EN', 'LED_DIN', 'LED_VCC'}
# +3V3-Stiche an Q6-Source und am alten Platz von R19 (Q6-S ist jetzt VSW, R19 sitzt bei U8)
OLD_3V3 = (126.0, 103.8, 128.5, 107.2)

os.makedirs(os.environ.get('NETDIR', 'netlist'), exist_ok=True)
(netlist,) = kicad_sch.export('hauptplatine.kicad_sch', 'netlist', os.environ.get('NETDIR', 'netlist')).written


def inbox(p, box):
    return box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]


with kicad_pcb.edit(BOARD) as b:
    gone = []
    for t in list(b.get_tracks()) + list(b.get_vias()):
        net = t.net.name if t.net else ''
        if net in RIP:
            gone.append(t); continue
        if net == '+3V3':
            pts = [t.position] if hasattr(t, 'drill_diameter') else [t.start, t.end]
            if all(inbox((p.x / 1e6, p.y / 1e6), OLD_3V3) for p in pts):
                gone.append(t)
    b.remove_items(gone)
    print('entfernt:', len(gone))
    print(b.import_netlist(str(netlist)).report)
    fps = {f.reference_field.text.value: f for f in b.get_footprints()}
    for k in NEW:
        x, y, d, _ = L.P[k]
        fps[k].position = Vector2.from_xy_mm(x, y)
        fps[k].orientation = Angle.from_degrees(d)
    b.update_items([fps[k] for k in NEW])
    print('Netze:', sorted({n.name for n in b.get_nets() if n.name in ('VSW', 'Net-(SW1-B)')}))
