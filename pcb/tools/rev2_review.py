#!/usr/bin/env python3
"""Schaltplan nach dem Review Rev. 2 (2026-12-07). Idempotent.

- Lade-LEDs D2/D3 entfallen (Status zeigt das Display). R3/R4 (47k) ziehen CHRG/STDBY direkt an +5V hoch,
  R25/R26 (100k) bilden mit R23/R24 (10k) den Teiler auf ~3,2 V für die GPIOs.
- GPIO2 (Strapping, muss beim Reset high sein) treibt jetzt LED_EN (R19 100k hält ihn high, Q6 aus),
  GPIO4 treibt LED_DIN. R20 entfällt (Pull-up am LED-Daten-Pin speiste die abgeschalteten WS2812).
- JP1 (RATE) offen: 10 SPS laut Specs, kein Dauerstrom über R12.
- R2 (PROG) 10k: Ladestrom 120 mA (10440, ~0,35 C).
- R28 100k Pull-down an der Basis von Q2 (Buzzer still beim Booten/Schlafen).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import Str, Sym, find, findall, load, prop, save  # noqa: E402
from schlib import ensure_lib_symbol, junction, lib_symbol, symbol, wire  # noqa: E402

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hauptplatine'))


def at(x):
    a = find(x, 'at')
    return (float(a[1]), float(a[2]))


def near(p, q):
    return abs(p[0] - q[0]) < 0.01 and abs(p[1] - q[1]) < 0.01


def syms(s):
    return {str(prop(x, 'Reference')[2]): x for x in findall(s, 'symbol') if prop(x, 'Reference')}


def setv(sym, value, lcsc):
    prop(sym, 'Value')[2] = Str(value)
    prop(sym, 'LCSC')[2] = Str(lcsc)


# --- Hauptblatt ---
s = load('hauptplatine.kicad_sch')
r = syms(s)
if 'D2' in r:
    for ref in ('D2', 'D3'):
        y = at(r[ref])[1]
        s.remove(r[ref])
        s.append(wire((123.19, y), (130.81, y)))      # LED-Platz überbrückt: R3/R4 direkt an +5V
    for ref in ('R3', 'R4'):
        setv(r[ref], '47k', 'C25819')
    s.remove(r['R20']); s.remove(r['#PWR45'])
    for g in findall(s, 'global_label'):
        p = at(g)
        if near(p, (114.3, 184.15)):
            s.remove(g)
        elif near(p, (130.81, 127.0)):    # ESP GPIO2
            g[1] = Str('LED_EN')
        elif near(p, (130.81, 132.08)):   # ESP GPIO4
            g[1] = Str('LED_DIN')
    setv(r['R2'], '10k', 'C25804')
    save('hauptplatine.kicad_sch', s)
    print('Hauptblatt: D2/D3/R20 entfernt, R3/R4 47k, GPIO2<->GPIO4, R2 10k')

# --- Status: Teiler 10k/100k ---
s = load('status.kicad_sch')
r = syms(s)
if str(prop(r['R25'], 'Value')[2]) != '100k':
    for ref in ('R25', 'R26'):
        setv(r[ref], '100k', 'C25803')
    save('status.kicad_sch', s)
    print('Status: R25/R26 100k')

# --- HX711: JP1 offen ---
s = load('hx711.kicad_sch')
for x in findall(s, 'symbol'):
    fp = prop(x, 'Footprint')
    if fp and 'SolderJumper-2_P1.3mm_Bridged2Bar' in str(fp[2]):
        fp[2] = Str('waage:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm')
        prop(x, 'Value')[2] = Str('Rate (offen 10 SPS)')
        save('hx711.kicad_sch', s)
        print('HX711: JP1 offen')

# --- Buzzer: R28 an der Basis von Q2 ---
s = load('buzzer.kicad_sch')
r = syms(s)
if 'R28' not in r:
    path = '/' + str(find(load('hauptplatine.kicad_sch'), 'uuid')[1]) + '/72cc215e-fba2-4925-b89f-218858c7bd14'
    libs = {str(x[1]): x for x in findall(find(s, 'lib_symbols'), 'symbol')}
    R = libs['Device:R']
    GND = libs.get('power:GND') or ensure_lib_symbol(s, lib_symbol('power:GND'))
    s.append(symbol(R, 'R28', '100k', (119.38, 111.76), footprint='waage:R_0603_1608Metric', lcsc='C25803',
                    project='hauptplatine', path=path, ref_off=(-2.54, -1.27), val_off=(-2.54, 1.27),
                    fields={'Description': 'Pull-down an der Basis: Buzzer aus, solange GPIO10 hochohmig ist'}))
    s.append(wire((119.38, 105.41), (119.38, 107.95)))
    s.append(junction((119.38, 105.41)))
    s.append(symbol(GND, '#PWR107', 'GND', (119.38, 115.57), project='hauptplatine', path=path,
                    ref_off=(0, 6.35), val_off=(0, 3.81)))
    save('buzzer.kicad_sch', s)
    print('Buzzer: R28 100k')

# --- Front-Platine: Touchmodule vorn (Sensor nach außen), ungenutzte Löcher H1/H2 weg ---
os.chdir('../frontplatine')
s = load('frontplatine.kicad_sch')
r = syms(s)
changed = False
for ref in ('J3', 'J4'):
    fp = prop(r[ref], 'Footprint')
    if str(fp[2]) != 'waage:Modul_TTP223_11x14mm_aussen':
        fp[2] = Str('waage:Modul_TTP223_11x14mm_aussen'); changed = True
for ref in ('H1', 'H2'):
    if ref in r:
        s.remove(r[ref]); changed = True
for t in findall(s, 'text'):
    if str(t[1]).startswith('Touch: fertige TTP223-Module (11 x 14 mm, Pins'):
        t[1] = Str('Touch: fertige TTP223-Module (11 x 14 mm) VORN auf der Front-Platine, Sensorflaeche nach aussen,\n'
                   'Bauteilseite zur Platine, auf Stiftleiste mit Kunststoff-Abstandshalter (2,5 mm). Pinfolge von der\n'
                   'Bauteilseite gesehen GND I/O VCC. Loetbruecken A/B offen: Ausgang aktiv high, Taster-Modus.')
        changed = True
if changed:
    save('frontplatine.kicad_sch', s)
    print('Front: J3/J4 Footprint aussen, H1/H2 entfernt')
