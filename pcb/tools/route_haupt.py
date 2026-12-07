"""Routing der Hauptplatine in Schritten (cad-Router mit Plan, keine Autorouter).
Innenlagen sind Ebenen (In1 GND, In2 +3V3) und bleiben frei; geroutet wird auf F.Cu und B.Cu.
GND/+3V3 laufen über die Ebenen (Vias: fanout_haupt.py).

Ausführen im Ordner pcb/hauptplatine: cad run ../tools/route_haupt.py <schritt> [<schritt> ...]
Schritte: hx, power, signal, usb, led, fix, rip:<netz>, net:<netz>
"""
import re
import sys

from cad import kicad_pcb
from cad.kicad import route

BOARD = 'hauptplatine.kicad_pcb'
TOP = ['F.Cu']
BOTH = {'F.Cu': 1, 'B.Cu': 1.5}

STEPS = {
    # HX711 nach Datenblatt: Eingangsfilter und Referenz nur oben, kurz, ohne Vias
    'hx': [
        {'net': 'Net-(U5-VBG)', 'layers': TOP, 'vias': 0, 'width': 0.25},
        {'net': 'Net-(U5-INA+)', 'layers': TOP, 'vias': 0, 'width': 0.25},
        {'net': 'Net-(U5-INA-)', 'layers': TOP, 'vias': 0, 'width': 0.25},
        {'net': '/HX711/A+_Green', 'layers': TOP, 'vias': 0, 'width': 0.25},
        {'net': '/HX711/A-_White', 'layers': TOP, 'vias': 0, 'width': 0.25},
        {'net': 'Net-(Q4-B)', 'layers': BOTH, 'vias': 2, 'width': 0.25},
        {'net': 'Net-(U5-VFB)', 'layers': BOTH, 'vias': 2, 'width': 0.25},
        {'net': '/HX711/E+_Red', 'layers': BOTH, 'vias': 2, 'width': 0.4},
        {'net': '/HX711/HX_VDD', 'layers': BOTH, 'vias': 2, 'width': 0.4},
        {'net': 'Net-(JP1-A)', 'layers': BOTH, 'vias': 2, 'width': 0.25},
    ],
    # Leistung: 0,5 mm (Netzklasse Power), Spitzen bis ca. 0,7 A
    'power': [
        {'net': n, 'layers': BOTH, 'width': 0.5} for n in
        ('/Drain', '-BATT', 'Net-(U3-VCC)', '+BATT', 'VSYS', '/VSW', 'Net-(U1-EN)', '+5V',
         'LED_VCC', 'Net-(BZ1--)')
    ],
    # ESP-Netze zuerst, in Pin-Reihenfolge an der dichten linken Modulkante (Pins 12-23), dann der Rest
    'signal': [
        {'net': n, 'layers': BOTH, 'width': 0.2} for n in
        ('BAT_SENSE', 'TOUCH_R', 'Buzzer', 'LED_EN', 'TOUCH_L', 'HX_CLK', 'HX_DAT', 'DP_SDA', 'DP_SCK',
         'LED_DIN', 'CHRG_IO', '/ESP_EN', 'STDBY_IO', 'DBG_TX',
         'Net-(U2-PROG)', 'Net-(J5-CC1)', 'Net-(J5-CC2)', '/OD', '/OC', '/CS',
         'Net-(Q2-B)', 'Net-(D6-DIN)', 'Net-(D6-DOUT)', 'CHRG', 'STDBY',
         'Net-(Q6-G)', 'Net-(Q7-B)', 'Net-(U8-Y)')
    ],
    # WS2812 aus VSW (rev2_led_vsys.py): Versorgung, Treiber, Pegelwandler
    'led': [{'net': n, 'layers': BOTH, 'width': 0.5} for n in ('/VSW', 'LED_VCC')] +
           [{'net': n, 'layers': BOTH, 'width': 0.2} for n in ('Net-(Q6-G)', 'Net-(Q7-B)', 'LED_EN', 'Net-(U8-Y)', 'LED_DIN')],
    'usb': [
        {'net': n, 'layers': BOTH, 'width': 0.25} for n in ('USB_DPOS', 'USB_DNEG')
    ],
}

ENTRY = {e['net']: e for s in STEPS.values() for e in s}
PLANES = {'GND', '+3V3'}
HX_AREA = (118.5, 136.6, 153.5, 146.8)   # HX711-Analogbereich: keine fremden Leitungen


def rip(b, nets):
    gone = [t for t in list(b.get_tracks()) + list(b.get_vias()) if t.net and t.net.name in nets]
    b.remove_items(gone)


def fix(b, rounds=8):
    """Offene Netze zuerst legen; Netze, die sie einmauern, entfernen und danach neu legen."""
    open_nets = []
    for _ in range(rounds):
        res = route(b, [ENTRY[n] for n in ENTRY], layers=BOTH, via_cost=6)
        failed = [l for l in res.human_lines() if l.startswith('NOT routed ')]
        if not failed:
            print('alle Netze verbunden'); return
        fail = []; block = []
        for l in failed:
            net = l[len('NOT routed '):].split(':')[0]
            fail.append(net)
            w = re.search(r'walled in by (.*?): no way out', l)
            if w:
                for x in re.split(r', | and ', w.group(1)):
                    x = x.replace(' (routed first in this plan)', '').strip()
                    if x in ENTRY and x not in fail:
                        block.append(x)
        fail = list(dict.fromkeys(fail)); block = [x for x in dict.fromkeys(block) if x not in fail]
        print('offen:', fail, '-> entferne', block)
        rip(b, block)
        res = route(b, [ENTRY[n] for n in fail + block], layers=BOTH, via_cost=6)
    print('\n'.join(l for l in res.human_lines() if l.startswith('NOT')))


with kicad_pcb.edit(BOARD) as b:
    for step in sys.argv[1:]:
        if step.startswith('avoid:'):   # avoid:<netz>: Netz neu, um den HX711-Analogbereich herum
            # Der Router kennt keine Sperrflächen, weicht aber Kupfer aus: vorübergehender Zaun ohne Netz
            from kicode.board_types import Track
            from kicode.geometry import Vector2
            from kicode.proto.board.board_types_pb2 import BoardLayer
            from kicode.util.units import from_mm
            x0, y0, x1, y1 = HX_AREA
            fence = []
            for layer in (BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu):
                for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                    tr = Track(); tr.start = Vector2.from_xy_mm(ax, ay); tr.end = Vector2.from_xy_mm(bx, by)
                    tr.width = from_mm(0.13); tr.layer = layer
                    fence.append(tr)
            b.create_items(fence)
            for net in step[6:].split(','):
                rip(b, {net})
                res = route(b, [ENTRY[net]], layers=BOTH, via_cost=6)
                print('\n'.join(l for l in res.human_lines() if not l.startswith('routed')))
            b.remove_items([t for t in b.get_tracks() if not t.net or not t.net.name])
            continue
        if step == 'fix':
            fix(b); continue
        if step.startswith('rip:'):   # Leitungen eines Netzes entfernen (zum Neu-Routen in anderer Reihenfolge)
            net = step[4:]
            gone = [t for t in list(b.get_tracks()) + list(b.get_vias()) if t.net and t.net.name == net]
            b.remove_items(gone)
            print('entfernt', net, len(gone))
            continue
        if step.startswith('net:'):   # ein Netz einzeln, Signalbreite
            w = 0.15 if step.endswith('!') else 0.2
            res = route(b, [{'net': step[4:].rstrip('!'), 'layers': BOTH, 'width': w}], layers=BOTH, via_cost=6)
            print('\n'.join(res.human_lines()))
            continue
        res = route(b, STEPS[step], layers=BOTH, via_cost=6)
        print('\n'.join(res.human_lines()))
    b.refill_zones()
