#!/usr/bin/env python3
"""HX711-Blatt Rev. 2 (Absprache 2026-12-06): Versorgung über Ferrit FB2 (eigenes Netz HX_VDD),
unbenutzter Kanal B (INB+/INB-) auf GND. Idempotent."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import Str, Sym, find, findall, load, prop, save  # noqa: E402
from schlib import U, ensure_lib_symbol, junction, lib_symbol, n, pin_end, symbol, wire  # noqa: E402

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hauptplatine'))
F = 'hx711.kicad_sch'
PATH = '/be341d02-7473-4d5b-acb2-decf1de2542c/0cd6eff9-7533-4288-b2a6-694aba9f57d0'
s = load(F)
refs = {str(prop(x, 'Reference')[2]): x for x in findall(s, 'symbol') if prop(x, 'Reference')}
if 'FB2' in refs:
    sys.exit('schon umgesetzt')


def label(name, at, rot):
    just = 'left bottom' if rot in (0, 90) else 'right bottom'
    return [Sym('label'), Str(name), [Sym('at'), n(at[0]), n(at[1]), n(rot)], [Sym('fields_autoplaced'), Sym('yes')],
            [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]], [Sym('justify')] + [Sym(j) for j in just.split()]],
            [Sym('uuid'), U()]]


def at(x):
    a = find(x, 'at'); return (float(a[1]), float(a[2]))


# 1) Sammelpunkt oben (drei +3V3 an einer Leitung) entfernen, dort FB2 einsetzen
for r in ('#SUPPLY0106', '#SUPPLY0107'):
    s.remove(refs[r])
for w in findall(s, 'wire'):
    pts = [(float(p[1]), float(p[2])) for p in findall(find(w, 'pts'), 'xy')]
    if all(abs(p[1] - 46.99) < 0.01 for p in pts):
        s.remove(w)
for j in findall(s, 'junction'):
    if at(j) == (171.45, 46.99):
        s.remove(j)
FB = ensure_lib_symbol(s, lib_symbol('Device:FerriteBead'))
GND = ensure_lib_symbol(s, lib_symbol('power:GND'))
FLG = find(s, 'lib_symbols') and [x for x in findall(find(s, 'lib_symbols'), 'symbol') if str(x[1]) == 'power:PWR_FLAG'][0]
fb_at = (165.1, 50.8)
s.append(symbol(FB, 'FB2', '600R@100MHz', fb_at, footprint='waage:L_0603_1608Metric', lcsc='C19330',
                project='hauptplatine', path=PATH, ref_off=(2.54, -1.27), val_off=(2.54, 1.27),
                fields={'Description': 'Ferrit: trennt die HX711-Versorgung (HX_VDD) von +3V3 (WLAN-Stromspitzen des ESP)'}))
p1, p2 = pin_end(FB, fb_at, 1), pin_end(FB, fb_at, 2)
top, bot = (p1, p2) if p1[1] < p2[1] else (p2, p1)
assert abs(top[1] - 46.99) < 0.01, top   # +3V3 (#PWR01) sitzt dort
end = (bot[0], bot[1] + 2.54)
s.append(wire(bot, end))
s.append(label('HX_VDD', end, 0))
s.append(symbol(FLG, '#FLG202', 'PWR_FLAG', (end[0] + 5.08, end[1]), project='hauptplatine', path=PATH,
                ref_off=(0, -6.35), val_off=(0, -3.81)))
s.append(wire(end, (end[0] + 5.08, end[1])))

# 2) übrige +3V3 im Blatt -> Label HX_VDD
for r, x in refs.items():
    if r.startswith('#') and str(find(x, 'lib_id')[1]) == 'power:+3V3' and r not in ('#PWR01', '#SUPPLY0106', '#SUPPLY0107'):
        s.append(label('HX_VDD', at(x), 90))
        s.remove(x)

# 3) INB+/INB- auf GND
for nc in findall(s, 'no_connect'):
    if at(nc) in ((187.96, 109.22), (187.96, 114.3)):
        s.remove(nc)
s += [wire((187.96, 109.22), (190.5, 109.22)), wire((187.96, 114.3), (190.5, 114.3)),
      wire((190.5, 109.22), (190.5, 116.84)), junction((190.5, 114.3))]
s.append(symbol(GND, '#PWR0201', 'GND', (190.5, 116.84), project='hauptplatine', path=PATH,
                ref_off=(0, 6.35), val_off=(0, 3.81)))
save(F, s)
print('FB2, HX_VDD, INB auf GND')
