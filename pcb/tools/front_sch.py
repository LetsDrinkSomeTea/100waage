#!/usr/bin/env python3
"""Erzeugt den Schaltplan der Front-Platine (pcb/frontplatine). Einmalig; danach in KiCad pflegen.

Front-Platine steht senkrecht vor der Hauptplatine und trägt:
- J1: 1x6 gerade Stiftleiste (Abstandshalter hinten), steckt in die liegende 1x6-Buchse J1 der Hauptplatine
- J2: fertiges 0,91"-OLED-Modul (SSD1306/SSD1315 128x32, I2C), direkt eingelötet
- J3/J4: fertige TTP223-Touchmodule links/rechts, Ausgang aktiv high (wie der alte Taster)
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Str, Sym, find, save  # noqa: E402
from schlib import (junction, ensure_lib_symbol, finish_sheet_file, glabel, lib_symbol, new_sheet_file, no_connect,  # noqa: E402
                    pin_end, symbol, text, wire)

PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(PCB, 'frontplatine')
PROJECT = 'frontplatine'


def main():
    os.makedirs(D, exist_ok=True)
    s = new_sheet_file()
    root = str(find(s, 'uuid')[1])
    path = '/' + root
    PIN = ensure_lib_symbol(s, lib_symbol('Connector:Conn_01x06_Pin'))
    SOCK4 = ensure_lib_symbol(s, lib_symbol('Connector:Conn_01x04_Socket'))
    MOD3 = ensure_lib_symbol(s, lib_symbol('Connector:Conn_01x03_Socket'))
    MH = ensure_lib_symbol(s, lib_symbol('Mechanical:MountingHole'))
    V33 = ensure_lib_symbol(s, lib_symbol('power:+3V3'))
    GND = ensure_lib_symbol(s, lib_symbol('power:GND'))
    FLG = ensure_lib_symbol(s, lib_symbol('power:PWR_FLAG'))
    pw = [0]

    def pwr(kind, at, rot=0):
        pw[0] += 1
        lib, val = (V33, '+3V3') if kind == '+3V3' else (GND, 'GND') if kind == 'GND' else (FLG, 'PWR_FLAG')
        ref = ('#FLG%02d' if kind == 'FLG' else '#PWR%02d') % pw[0]
        # Lage des Wert-Texts je nach Richtung des Symbols
        d = {('+3V3', 0): (0, -3.81), ('GND', 0): (0, 3.81), ('GND', 270): (-6.35, 0), ('GND', 90): (3.81, 0),
             ('+3V3', 90): (-6.35, 0), ('+3V3', 270): (3.81, 0), ('FLG', 0): (0, -3.81), ('FLG', 180): (0, 3.81)}[(kind, rot)]
        s.append(symbol(lib, ref, val, at, rot, project=PROJECT, path=path,
                        ref_off=(d[0], d[1] - 2.54), val_off=d, field_rot=rot if rot in (90, 270) else 0))

    s.append(text('Front-Platine 100waage: steht senkrecht vor der Hauptplatine (J1 steckt in deren liegende Buchse J1).\n'
                  'Belegung J1 = Hauptplatine J1: 1 +3V3, 2 SDA, 3 SCL, 4 TOUCH_L, 5 TOUCH_R, 6 GND.\n'
                  'I2C-Pull-ups sitzen auf der Hauptplatine (R21/R22).', (25.4, 22.86)))

    # J1 Winkelstecker
    j1 = (40.64, 58.42)
    s.append(symbol(PIN, 'J1', 'Haupt 1x06', j1, footprint='waage:PinHeader_1x06_P2.54mm_SMD_Staggered',
                    lcsc='C41417363', project=PROJECT, path=path, ref_off=(-1.27, -7.62), val_off=(-1.27, 10.16)))
    p = {i: pin_end(PIN, j1, i) for i in range(1, 7)}
    for i, name in ((2, 'SDA'), (3, 'SCL'), (4, 'TOUCH_L'), (5, 'TOUCH_R')):
        s.append(glabel(name, p[i], 0))
    a = (p[1][0] + 5.08, p[1][1])
    s.append(wire(p[1], a))
    pwr('+3V3', a)
    b = (p[6][0] + 5.08, p[6][1])
    s.append(wire(p[6], b))
    pwr('GND', b)
    c = (b[0] + 10.16, b[1])
    s.append(wire(b, c))
    pwr('FLG', c, 180)
    f = (a[0] + 10.16, a[1])
    s.append(wire(a, f))
    pwr('FLG', f)

    # J2 OLED-Modul (Pinfolge der verbreiteten 0,91"-Module: GND VCC SCL SDA)
    s.append(text('OLED 0,91" 128x32 (SSD1306/SSD1315), fertiges Modul, Pinfolge GND VCC SCK SDA.\n'
                  'Modul liegt flach auf der Vorderseite, Stiftleiste direkt eingeloetet.', (25.4, 83.82)))
    j2 = (45.72, 101.6)
    s.append(symbol(SOCK4, 'J2', 'OLED 0.91in', j2, footprint='waage:Modul_OLED_0.91in_128x32',
                    project=PROJECT, path=path, in_bom=False, ref_off=(2.54, -5.08), val_off=(2.54, 7.62)))
    q = {i: pin_end(SOCK4, j2, i) for i in range(1, 5)}
    g = (q[1][0] - 5.08, q[1][1])
    s.append(wire(q[1], g))
    pwr('GND', (g[0], g[1]), 270)
    v = (q[2][0] - 5.08, q[2][1])
    s.append(wire(q[2], v))
    pwr('+3V3', (v[0] - 0, v[1]), 90)
    s.append(glabel('SCL', q[3], 180))
    s.append(glabel('SDA', q[4], 180))

    # Touch: fertige TTP223-Module (11 x 14 mm, GND I/O VCC), Werkseinstellung A/B offen:
    # Ausgang aktiv high, Taster-Modus. Modul sitzt auf der Rückseite, Sensorfläche zeigt durch die Platine nach vorn.
    s.append(text('Touch: fertige TTP223-Module (11 x 14 mm, Pins GND I/O VCC), hinten OHNE Abstandshalter flach aufgeloetet.\n'
                  'Sensorflaeche des Moduls zeigt durch die Front-Platine nach vorn (dort kein Kupfer).\n'
                  'Loetbruecken A/B offen lassen: Ausgang aktiv high, Taster-Modus (wie der alte Taster).', (114.3, 22.86)))
    for k, (ref, side) in enumerate((('J3', 'TOUCH_L'), ('J4', 'TOUCH_R'))):
        at = (165.1, 58.42 + k * 30.48)
        s.append(symbol(MOD3, ref, 'TTP223-Modul ' + ('links' if k == 0 else 'rechts'), at,
                        footprint='waage:Modul_TTP223_11x14mm', project=PROJECT, path=path, in_bom=False,
                        ref_off=(2.54, -5.08), val_off=(2.54, 5.08)))
        q = {i: pin_end(MOD3, at, i) for i in range(1, 4)}
        g = (q[1][0] - 5.08, q[1][1])
        s.append(wire(q[1], g))
        pwr('GND', g, 270)
        s.append(glabel(side, q[2], 180))
        v = (q[3][0] - 5.08, q[3][1])
        s.append(wire(q[3], v))
        pwr('+3V3', v, 90)

    # Befestigung
    for i, x in enumerate((40.64, 55.88)):
        s.append(symbol(MH, 'H%d' % (i + 1), 'M2.5', (x, 139.7), footprint='waage:MountingHole_2.7mm_M2.5',
                        project=PROJECT, path=path, in_bom=False))
    s.append([Sym('sheet_instances'), [Sym('path'), Str('/'), [Sym('page'), Str('1')]]])
    finish_sheet_file(s)
    save(os.path.join(D, 'frontplatine.kicad_sch'), s)

    # Projektdatei aus der Hauptplatine ableiten (gleiche Regeln/Netzklassen)
    pro = json.load(open(os.path.join(PCB, 'hauptplatine', 'hauptplatine.kicad_pro')))
    pro['meta']['filename'] = 'frontplatine.kicad_pro'
    pro['sheets'] = [[root, 'Root']]
    pro['schematic']['top_level_sheets'] = [{'filename': 'frontplatine.kicad_sch', 'name': 'frontplatine', 'uuid': root}]
    pro['schematic']['used_designators'] = ''
    pro['boards'] = []
    json.dump(pro, open(os.path.join(D, 'frontplatine.kicad_pro'), 'w'), indent=2)
    for t in ('sym-lib-table', 'fp-lib-table'):
        src = open(os.path.join(PCB, 'hauptplatine', t)).read()
        if t == 'sym-lib-table':
            src = '\n'.join(l for l in src.splitlines() if 'BiFi' not in l and 'eagle' not in l) + '\n'
        open(os.path.join(D, t), 'w').write(src)
    print('ok', root)


if __name__ == '__main__':
    main()
