#!/usr/bin/env python3
"""WS2812 aus VSW statt +3V3 (Review kicad-happy 2026-12-07). Idempotent.

Die WS2812B-V6 brauchen laut Datenblatt mindestens 3,5 V (Kennwerte ab 4,5 V); an +3V3 lagen sie darunter.
- LED_VCC kommt jetzt aus VSW (VSYS hinter SW1: Akku 3,0-4,2 V bzw. USB ~4,65 V) über Q6.
- Q6 sperrt bei 4,65 V an der Source mit 3,3 V am Gate nicht sicher, deshalb NPN-Treiber Q7:
  LED_EN high = LEDs an. R30 10k Basis, R31 100k Pull-down (aus beim Booten und im Deep-Sleep), R29 100k Gate->VSW.
- LED_EN und LED_DIN tauschen die Pins: LED_EN an GPIO4 (kein Strapping), LED_DIN an GPIO2.
  R19 (100k nach +3V3) bleibt als Strapping-Pull-up an GPIO2 und sitzt jetzt bei R21/R22.
- U8 SN74LV1T34 (aus LED_VCC versorgt) hebt LED_DIN auf den LED-Pegel. Ohne LED_VCC ist er stromlos;
  sein Eingang verträgt dann die 3,3 V von R19 (TI: max. ±1 µA bei VCC = 0 V), die abgeschalteten LEDs werden
  nicht über DIN gespeist.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import Str, Sym, find, findall, load, prop, save  # noqa: E402
from schlib import U, _p, ensure_lib_symbol, glabel, junction, lib_symbol, n, no_connect, symbol, text, wire  # noqa: E402

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hauptplatine'))
PROJECT = 'hauptplatine'


def at(x):
    a = find(x, 'at')
    return (float(a[1]), float(a[2]))


def near(p, q):
    return abs(p[0] - q[0]) < 0.01 and abs(p[1] - q[1]) < 0.01


def syms(s):
    return {str(prop(x, 'Reference')[2]): x for x in findall(s, 'symbol') if prop(x, 'Reference')}


def label(name, pos, rot=0):
    just = {0: 'left', 180: 'right', 90: 'left', 270: 'right'}[rot]
    return [Sym('label'), Str(name), [Sym('at'), n(pos[0]), n(pos[1]), n(rot)], [Sym('fields_autoplaced'), Sym('yes')],
            [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]], [Sym('justify'), Sym(just), Sym('bottom')]],
            [Sym('uuid'), U()]]


def move(sym, pos):
    """Symbol samt Feldern verschieben (Felder behalten ihren Abstand)."""
    x0, y0 = at(sym)
    dx, dy = pos[0] - x0, pos[1] - y0
    a = find(sym, 'at')
    a[1], a[2] = n(pos[0]), n(pos[1])
    for p in findall(sym, 'property'):
        pa = find(p, 'at')
        pa[1], pa[2] = n(float(pa[1]) + dx), n(float(pa[2]) + dy)


def wire_pts(w):
    return [(float(q[1]), float(q[2])) for q in findall(find(w, 'pts'), 'xy')]


R = {'10k': 'C25804', '100k': 'C25803'}
RFP = 'waage:R_0603_1608Metric'

# ---------------- Hauptblatt ----------------
s = load('hauptplatine.kicad_sch')
r = syms(s)
root = '/' + str(find(s, 'uuid')[1])
if 'Q7' not in r:
    # ESP: GPIO2 -> LED_DIN, GPIO4 -> LED_EN
    for g in findall(s, 'global_label'):
        p = at(g)
        if near(p, (130.81, 127.0)):
            g[1] = Str('LED_DIN')
        elif near(p, (130.81, 132.08)):
            g[1] = Str('LED_EN')
        elif near(p, (259.08, 132.08)) and str(g[1]) == 'LED_EN':
            s.remove(g)                                   # Gate hängt jetzt am Treiber
    for w in findall(s, 'wire'):
        if sorted(wire_pts(w)) == [(259.08, 128.27), (259.08, 132.08)]:
            s.remove(w)                                   # R19 nicht mehr am Gate

    # R19 als Strapping-Pull-up an GPIO2 neben R21/R22
    move(r['R19'], (114.3, 180.34))
    move(r['#PWR42'], (114.3, 176.53))
    s.append(glabel('LED_DIN', (114.3, 184.15), rot=270))

    # Q6-Source an VSW statt +3V3
    s.remove(r['#PWR41'])
    s.append(label('VSW', (243.84, 127.0), rot=90))
    s.append(label('VSW', (21.59, 36.83), rot=180))       # Netz hinter SW1 benennen

    # Treiber: Gate-Pull-up R29, NPN Q7, R30/R31
    Rsym = ensure_lib_symbol(s, lib_symbol('Device:R'))
    Q = ensure_lib_symbol(s, lib_symbol('Transistor_BJT:MMBT5551L'))
    GND = ensure_lib_symbol(s, lib_symbol('power:GND'))
    s.append(wire((259.08, 132.08), (276.86, 132.08)))
    s.append(symbol(Rsym, 'R29', '100k', (271.78, 124.46), footprint=RFP, lcsc=R['100k'], project=PROJECT, path=root,
                    fields={'Description': 'Gate-Pull-up Q6 nach VSW: LEDs aus, solange Q7 sperrt'}))
    s.append(label('VSW', (271.78, 120.65), rot=90))
    s.append(wire((271.78, 128.27), (271.78, 132.08)))
    s.append(junction((271.78, 132.08)))
    s.append(symbol(Q, 'Q7', 'MMBT5551', (274.32, 137.16), footprint='waage:SOT-23', lcsc='C2145', project=PROJECT,
                    path=root, ref_off=(5.08, -1.27), val_off=(5.08, 1.27)))
    s.append(symbol(Rsym, 'R30', '10k', (264.16, 137.16), rot=90, footprint=RFP, lcsc=R['10k'], project=PROJECT,
                    path=root, ref_off=(0, -2.54), val_off=(0, 2.54), field_rot=0))
    s.append(wire((267.97, 137.16), (269.24, 137.16)))
    s.append(junction((269.24, 137.16)))
    s.append(glabel('LED_EN', (260.35, 137.16), rot=180))
    s.append(symbol(Rsym, 'R31', '100k', (269.24, 140.97), footprint=RFP, lcsc=R['100k'], project=PROJECT, path=root,
                    ref_off=(-6.35, 0), val_off=(-6.35, 2.54),
                    fields={'Description': 'Basis-Pull-down Q7: LEDs aus beim Booten und im Deep-Sleep'}))
    s.append(symbol(GND, '#PWR108', 'GND', (269.24, 144.78), project=PROJECT, path=root, ref_off=(0, 6.35), val_off=(0, 3.81)))
    s.append(symbol(GND, '#PWR109', 'GND', (276.86, 142.24), project=PROJECT, path=root, ref_off=(0, 6.35), val_off=(0, 3.81)))

    # Unterplan "status" etwas tiefer (Platz für die GND-Symbole)
    sh = [x for x in findall(s, 'sheet') if str(find(x, 'property')[2]) == 'status'][0]
    a = find(sh, 'at'); a[2] = n(149.86)
    for p in findall(sh, 'property'):
        pa = find(p, 'at'); pa[2] = n(float(pa[2]) + 3.81)

    for t in findall(s, 'text'):
        if str(t[1]).startswith('LED-Versorgung WS2812'):
            t[1] = Str('LED-Versorgung WS2812 aus VSW (LED_EN high = an)')
    save('hauptplatine.kicad_sch', s)
    print('Hauptblatt: Q7/R29-R31, VSW, LED_EN<->LED_DIN, R19 verschoben')

# ---------------- Status: Pegelwandler U8 ----------------
s = load('status.kicad_sch')
r = syms(s)
if 'U8' not in r:
    path = str(find(find(find(r['R27'], 'instances'), 'project'), 'path')[1])
    for g in findall(s, 'global_label'):
        if str(g[1]) == 'LED_DIN':
            a = find(g, 'at'); a[1] = n(130.81)
            ia = find(find(g, 'property'), 'at'); ia[1] = n(130.81)
    Usym = ensure_lib_symbol(s, lib_symbol('Logic_LevelTranslator:SN74LV1T34DBV'))
    C = ensure_lib_symbol(s, lib_symbol('Device:C'))
    GND = ensure_lib_symbol(s, lib_symbol('power:GND'))
    s.append(symbol(Usym, 'U8', 'SN74LV1T34DBVR', (138.43, 63.5), footprint='waage:SOT-23-5', lcsc='C100024',
                    project=PROJECT, path=path, ref_off=(2.54, -8.89), val_off=(2.54, 8.89),
                    fields={'Description': 'Pegelwandler 3,3 V -> LED_VCC für WS2812-DIN (stromlos mit LEDs aus, Eingang max. 1 µA bei VCC = 0 V)'}))
    s.append(wire((146.05, 63.5), (151.13, 63.5)))
    s.append(glabel('LED_VCC', (138.43, 55.88), rot=90))
    s.append(symbol(GND, '#PWR110', 'GND', (138.43, 71.12), project=PROJECT, path=path, ref_off=(0, 6.35), val_off=(0, 3.81)))
    s.append(no_connect((133.35, 60.96)))
    s.append(symbol(C, 'C21', '100nF', (137.16, 88.9), footprint='waage:C_0603_1608Metric', lcsc='C14663',
                    project=PROJECT, path=path))
    s.append(glabel('LED_VCC', (137.16, 85.09), rot=90))
    s.append(symbol(GND, '#PWR111', 'GND', (137.16, 92.71), project=PROJECT, path=path, ref_off=(0, 6.35), val_off=(0, 3.81)))
    for t in findall(s, 'text'):
        if str(t[1]).startswith('Unterleuchtung'):
            t[1] = Str('Unterleuchtung: 2x WS2812B-V6 an beiden Enden der Platine (optional bestueckbar)\n'
                       'LED_VCC = VSW (Akku 3,0-4,2 V / USB ~4,65 V) ueber P-FET Q6, LED_EN (IO4) high = an.\n'
                       'Datenblatt: VDD min. 3,5 V. U8 hebt LED_DIN (IO2) auf LED_VCC-Pegel.')
        elif str(t[1]).startswith('C17 an D6'):
            t[1] = Str('C17 an D6, C18 an D7, C21 an U8 platzieren')
    save('status.kicad_sch', s)
    print('Status: U8 SN74LV1T34 + C21')
