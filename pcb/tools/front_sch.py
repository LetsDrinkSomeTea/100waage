#!/usr/bin/env python3
"""Erzeugt den Schaltplan der Front-Platine (pcb/frontplatine). Einmalig; danach in KiCad pflegen.

Front-Platine steht senkrecht auf der Hauptplatine und trägt:
- J1: 1x6 Winkel-Stiftleiste, steckt in J1 (1x6 Buchse) der Hauptplatine
- J2: 1x4 Buchse für das fertige 0,91"-OLED-Modul (SSD1306 128x32, I2C)
- U1/U2: TTP223 mit Touch-Flächen E1 (links) / E2 (rechts), Ausgang aktiv high (wie der alte Taster)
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
    TTP = ensure_lib_symbol(s, lib_symbol('waage:TTP223'))
    C = ensure_lib_symbol(s, lib_symbol('Device:C'))
    PAD = ensure_lib_symbol(s, lib_symbol('Connector_Generic:Conn_01x01'))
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
             ('+3V3', 90): (-6.35, 0), ('FLG', 0): (0, -3.81), ('FLG', 180): (0, 3.81)}[(kind, rot)]
        s.append(symbol(lib, ref, val, at, rot, project=PROJECT, path=path,
                        ref_off=(d[0], d[1] - 2.54), val_off=d, field_rot=rot if rot in (90, 270) else 0))

    s.append(text('Front-Platine 100waage: steht senkrecht auf der Hauptplatine (J1 steckt in deren J1).\n'
                  'Belegung J1 = Hauptplatine J1: 1 +3V3, 2 SDA, 3 SCL, 4 TOUCH_L, 5 TOUCH_R, 6 GND.\n'
                  'I2C-Pull-ups sitzen auf der Hauptplatine (R21/R22).', (25.4, 22.86)))

    # J1 Winkelstecker
    j1 = (40.64, 58.42)
    s.append(symbol(PIN, 'J1', 'Haupt 1x06', j1, footprint='waage:PinHeader_1x06_P2.54mm_Horizontal',
                    lcsc='C56816', project=PROJECT, path=path, ref_off=(-1.27, -7.62), val_off=(-1.27, 10.16)))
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
    s.append(text('OLED 0,91" 128x32 (SSD1306), Modul mit 4-Pin-Stiftleiste.\n'
                  'Vor dem Bestellen die Pinfolge des eigenen Moduls pruefen (GND VCC SCL SDA)!', (25.4, 83.82)))
    j2 = (45.72, 101.6)
    s.append(symbol(SOCK4, 'J2', 'OLED 0.91in', j2, footprint='waage:PinSocket_1x04_P2.54mm_Vertical',
                    lcsc='C2718488', project=PROJECT, path=path, ref_off=(2.54, -5.08), val_off=(2.54, 7.62)))
    q = {i: pin_end(SOCK4, j2, i) for i in range(1, 5)}
    g = (q[1][0] - 5.08, q[1][1])
    s.append(wire(q[1], g))
    pwr('GND', (g[0], g[1]), 270)
    v = (q[2][0] - 5.08, q[2][1])
    s.append(wire(q[2], v))
    pwr('+3V3', (v[0] - 0, v[1]), 90)
    s.append(glabel('SCL', q[3], 180))
    s.append(glabel('SDA', q[4], 180))

    # Touch-Kanäle
    s.append(text('Touch: TTP223, AHLB=GND -> Ausgang aktiv high, TOG=GND -> Taster-Modus.\n'
                  'Cs (C3/C4) stellt die Empfindlichkeit ein: unbestueckt = am empfindlichsten,\n'
                  'bis ~50 pF fuer dickere Abdeckungen. Touch-Flaeche E1/E2 auf der Vorderseite.', (114.3, 22.86)))
    for k, (u, e, cs, cd, side) in enumerate((('U1', 'E1', 'C3', 'C1', 'TOUCH_L'), ('U2', 'E2', 'C4', 'C2', 'TOUCH_R'))):
        x0 = 165.1
        y0 = 58.42 + k * 45.72
        at = (x0, y0)
        s.append(symbol(TTP, u, 'TTP223', at, footprint='waage:SOT-23-6', lcsc='C42422127', project=PROJECT,
                        path=path, ref_off=(2.54, -11.43), val_off=(2.54, 11.43)))
        pwr('+3V3', pin_end(TTP, at, 5))
        pwr('GND', pin_end(TTP, at, 2))
        s.append(glabel(side, pin_end(TTP, at, 1), 0))
        # AHLB, TOG auf GND
        p4, p6 = pin_end(TTP, at, 4), pin_end(TTP, at, 6)
        t4, t6 = (p4[0] - 2.54, p4[1]), (p6[0] - 2.54, p6[1])
        s.append(wire(p4, t4))
        s.append(wire(p6, t6))
        s.append(wire(t4, t6))
        s.append(junction(t6))
        t = (t6[0], t6[1] + 5.08)
        s.append(wire(t6, t))
        pwr('GND', t)
        # Touch-Fläche und Cs
        pi = pin_end(TTP, at, 3)
        pad_at = (pi[0] - 22.86, pi[1])
        s.append(symbol(PAD, e, 'Touch ' + ('links' if k == 0 else 'rechts'), pad_at, rot=180, mirror=None,
                        footprint='waage:TouchPad_D12mm', project=PROJECT, path=path, in_bom=False,
                        ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81)))
        pp = pin_end(PAD, pad_at, 1, 180)
        s.append(wire(pp, pi))
        cs_at = (pi[0] - 10.16, pi[1] + 7.62)
        s.append(symbol(C, cs, 'Cs', cs_at, footprint='waage:C_0603_1608Metric', project=PROJECT, path=path,
                        fields={'DNP-Hinweis': 'optional, 5-50 pF NP0'}))
        sym = s[-1]
        find(sym, 'dnp')[1] = Sym('yes')
        top = pin_end(C, cs_at, 1)
        s.append(wire(top, (top[0], pi[1])))
        s.append(junction((top[0], pi[1])))
        pwr('GND', pin_end(C, cs_at, 2))
        # Abblockkondensator
        cd_at = (x0 + 20.32, y0 - 15.24)
        s.append(symbol(C, cd, '100nF', cd_at, footprint='waage:C_0603_1608Metric', lcsc='C1591',
                        project=PROJECT, path=path))
        pwr('+3V3', pin_end(C, cd_at, 1))
        pwr('GND', pin_end(C, cd_at, 2))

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
