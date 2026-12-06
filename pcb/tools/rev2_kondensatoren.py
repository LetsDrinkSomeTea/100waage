#!/usr/bin/env python3
"""Datenblatt-Abgleich Rev. 2: 100 nF auf Basic-Teil C14663, C19 (10 µF am ESP-3V3, Espressif-Referenz)
und C20 (10 µF am TP4056-Eingang, Datenblatt TP4056). Idempotent."""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import Str, find, findall, load, prop, save, walk  # noqa: E402
from schlib import symbol, text  # noqa: E402

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hauptplatine'))
for f in glob.glob('*.kicad_sch'):
    s = load(f)
    n = 0
    for sy in findall(s, 'symbol'):
        p = prop(sy, 'LCSC')
        if p and str(p[2]) == 'C1591':
            p[2] = Str('C14663'); n += 1
    if n:
        save(f, s); print(f, n, 'x 100nF -> C14663')

s = load('hauptplatine.kicad_sch')
refs = {str(prop(x, 'Reference')[2]) for x in findall(s, 'symbol') if prop(x, 'Reference')}
if 'C19' not in refs:
    root = '/' + str(find(s, 'uuid')[1])
    libs = {str(x[1]): x for x in findall(find(s, 'lib_symbols'), 'symbol')}
    pw = max(int(r[4:]) for r in refs if r.startswith('#PWR')) + 1
    # freie Stelle: rechts unten auf dem Blatt (y 230..250)
    for k, (ref, net, x) in enumerate((('C19', '+3V3', 40.64), ('C20', '+5V', 60.96))):
        y = 243.84
        s.append(symbol(libs['Device:C'], ref, '10uF', (x, y), footprint='waage:C_0805_2012Metric', lcsc='C15850',
                        project='hauptplatine', path=root))
        s.append(symbol(libs['power:' + net], '#PWR%03d' % pw, net, (x, y - 3.81), project='hauptplatine', path=root,
                        ref_off=(0, 3.81), val_off=(0, -3.81))); pw += 1
        s.append(symbol(libs['power:GND'], '#PWR%03d' % pw, 'GND', (x, y + 3.81), project='hauptplatine', path=root,
                        ref_off=(0, 6.35), val_off=(0, 3.81))); pw += 1
    s.append(text('C19: 10 µF direkt am 3V3-Pin des ESP32-C3-MINI-1 (Espressif-Referenz: 10 µF + 100 nF, hier C15).\n'
                  'C20: 10 µF am VCC-Eingang des TP4056 (Datenblatt-Applikation).', (25.4, 233.68)))
    save('hauptplatine.kicad_sch', s); print('C19, C20 eingefügt')
