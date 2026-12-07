#!/usr/bin/env python3
"""GND-Vias am ESP32-C3-MINI-1 (U6) aufräumen. Wiederholbar, ändert die Datei als Text (Format bleibt KiCad 10).

fanout_haupt.py hatte jedem GND-Pad ein Via auf den nächsten freien Platz gesetzt (Stiche in alle Richtungen).
Jetzt:
- Mittelfläche (9 Felder): Vias über der mittleren und rechten Spalte und unter der rechten,
  senkrechter Stich, 0,2 mm Abstand zum Pad (dfm_fix.py); sonst kein Platz (ESP_EN, Buzzer).
  Die Felder hängen über die GND-Fläche auf F.Cu ohnehin zusammen (zone_connect solid).
- Pins 36-48 (rechte Reihe): je ein Via in gerader Reihe links neben dem Pin, waagrechter Stich.
- Pins 1 und 2: Via senkrecht darüber.

Ausführen im Ordner pcb: python3 tools/esp_gnd_vias.py
"""
import re
import uuid

BOARD = 'hauptplatine/hauptplatine.kicad_pcb'
EP = [(x, y) for y in (106.025, 108.0, 109.975) for x in (171.825, 173.8, 175.775)]
RIGHT = [(178.7, round(103.2 + 0.8 * i, 3)) for i in range(13)]          # Pins 48 .. 36
TOP = [(177.8, 102.1), (177.0, 102.1)]                                    # Pins 1, 2
PADS = EP + RIGHT + TOP

NEW = []   # (Pad, Via)
for cx in (173.8, 175.775):
    NEW.append(((cx, 106.025), (cx, 104.8)))
NEW.append(((175.775, 109.975), (175.775, 111.2)))   # unter der Mitte läuft Buzzer auf B.Cu
for p in RIGHT:
    NEW.append((p, (177.55, p[1])))
for p in TOP:
    NEW.append((p, (p[0], 101.2)))

src = open(BOARD).read()
blocks = re.compile(r'\n\t\((segment|via)\n(?:\t\t.*\n)*?\t\)', re.M)


def num(s):
    return tuple(float(v) for v in s.split())


def near(a, b, tol=0.01):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


# Stiche, die an einem dieser Pads beginnen (GND, F.Cu), und die Vias an ihrem Ende entfernen
ends, drop = [], []
for m in blocks.finditer(src):
    t = m.group(0)
    if m.group(1) != 'segment' or '(net "GND")' not in t or '"F.Cu"' not in t:
        continue
    s = num(re.search(r'\(start ([\d. ]+)\)', t).group(1))
    e = num(re.search(r'\(end ([\d. ]+)\)', t).group(1))
    for a, b in ((s, e), (e, s)):
        if any(near(a, p) for p in PADS):
            drop.append(m.span()); ends.append(b)
            break
for m in blocks.finditer(src):
    t = m.group(0)
    if m.group(1) == 'via' and '(net "GND")' in t:
        at = num(re.search(r'\(at ([\d. ]+)\)', t).group(1))
        if any(near(at, e) for e in ends):
            drop.append(m.span())
out, last = [], 0
for a, b in sorted(set(drop)):
    out.append(src[last:a]); last = b
src = ''.join(out) + src[last:]

add = []
for pad, via in NEW:
    add.append(f'\n\t(segment\n\t\t(start {pad[0]:g} {pad[1]:g})\n\t\t(end {via[0]:g} {via[1]:g})\n\t\t(width 0.4)\n'
               f'\t\t(layer "F.Cu")\n\t\t(net "GND")\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
    add.append(f'\n\t(via\n\t\t(at {via[0]:g} {via[1]:g})\n\t\t(size 0.6)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n'
               f'\t\t(net "GND")\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
i = src.find('\n\t(zone')
src = src[:i] + ''.join(add) + src[i:]
open(BOARD, 'w').write(src)
print(f'entfernt: {len(set(drop))} Stiche/Vias, neu: {len(NEW)} Stiche + Vias')
