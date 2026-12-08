"""Dateien für eine JLCPCB-Bestückung (PCBA) der Hauptplatine: Stückliste und Bestückungsdatei (CPL).

Ausführen im Ordner pcb (nach tools/fertigung.sh):
    python3 tools/jlc_pcba.py          # nur SMD, J1/J6/SW1 (THT) lötest du selbst
    python3 tools/jlc_pcba.py --tht    # THT-Teile mitbestücken lassen (kostet bei JLC extra)
->  fertigung/hauptplatine-jlc-bom.csv, fertigung/hauptplatine-jlc-cpl.csv, fertigung/JLC-PCBA.md

Drehung: JLC legt die Bauteile nach eigenen Bibliotheksmodellen ab, die bei manchen Bauformen anders gedreht sind als
die KiCad-Footprints. ROT enthält die üblichen Korrekturen (Gemeinschaftsliste für KiCad -> JLC); alles andere bleibt
wie in KiCad. **In der Bestückungsvorschau von JLC jedes Teil prüfen** (Pin 1, Polung), vor allem die mit "prüfen".
"""
import csv, json, re, sys, time, urllib.request

THT = {'J1', 'J6', 'SW1'}          # Durchsteckteile
WITH_THT = '--tht' in sys.argv

ROT = [   # (Footprint-Regex, Korrektur in Grad, gesichert?)
    (r'^SOT-23(-\d)?$', 180, True),
    (r'^SOIC-', 270, True),
    (r'^LED_WS2812B_PLCC4', 180, True),
    (r'^PinSocket_1x\d+_P2.54mm_Horizontal', 270, True),
    (r'^JST_ZH_.*_Vertical', 180, False),
]
# JLC-Modelle mit eigener Lage (Korrektur ersetzt die der Bauform), geprüft in der JLC-Vorschau 2026-12-08:
# RT9080 (TSOT-23-5), DW01A und USBLC6-2SC6 (SOT-23-6) liegen sonst um 90° quer. SN74LV1T34 (SOT-23-5) passt mit +180.
ROT_LCSC = {'C841192': 270, 'C351410': 270, 'C7519': 270}
# Ohne Korrektur richtig: BT1, BZ1, D4/D5, J5, SW1, SW2, U6; FS8205A (Q1) passt mit +180. Noch offen:
CHECK_REF = set()
# THT-Teile: KiCad legt den Ursprung auf Pin 1, JLC erwartet die Mitte der Pinreihe.
MITTE = {'J1', 'J6'}


def corr(ref, fp, c):
    if c in ROT_LCSC:
        return ROT_LCSC[c], ref not in CHECK_REF
    for rx, d, sure in ROT:
        if re.search(rx, fp):
            return d, sure and ref not in CHECK_REF
    return 0, ref not in CHECK_REF


def pin_mitte():
    """Mitte der Pads je Referenz aus MITTE (Platinenkoordinaten, y nach unten)."""
    import math
    s = open('hauptplatine/hauptplatine.kicad_pcb').read()
    idx = [m.start() for m in re.finditer(r'\n\t\(footprint ', s)] + [len(s)]
    out = {}
    for a, b in zip(idx, idx[1:]):
        f = s[a:b]
        ref = re.search(r'\(property "Reference" "([^"]+)"', f).group(1)
        if ref not in MITTE:
            continue
        at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', f)
        x, y, r = float(at.group(1)), float(at.group(2)), math.radians(float(at.group(3) or 0))
        pts = [(x + float(px) * math.cos(r) + float(py) * math.sin(r), y - float(px) * math.sin(r) + float(py) * math.cos(r))
               for px, py in re.findall(r'\(pad "\d+" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)', f)]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        out[ref] = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    return out


bom = list(csv.DictReader(open('hauptplatine/hauptplatine_bom.csv')))
pos = {r['Ref']: r for r in csv.DictReader(open('fertigung/hauptplatine-pos.csv'))}
lcsc_of, keep = {}, []
for r in bom:
    refs = r['Referenz'].split(',')
    if not r['LCSC'] or r['DNP']:
        continue
    refs = [x for x in refs if WITH_THT or x not in THT]
    if not refs:
        continue
    fp = r['Footprint'].split(':')[-1]
    keep.append((r['Wert'], refs, fp, r['LCSC']))
    for x in refs:
        lcsc_of[x] = r['LCSC']
mitte = pin_mitte()

with open('fertigung/hauptplatine-jlc-bom.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'JLCPCB Part #'])
    for val, refs, fp, c in keep:
        w.writerow([val, ','.join(refs), fp, c])

pruefen = []
with open('fertigung/hauptplatine-jlc-cpl.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for ref in sorted(lcsc_of, key=lambda s: (re.sub(r'\d', '', s), int(re.sub(r'\D', '', s) or 0))):
        p = pos[ref]
        d, sure = corr(ref, p['Package'], lcsc_of[ref])
        rot = (float(p['Rot']) + d) % 360
        px, py = (mitte[ref][0], -mitte[ref][1]) if ref in mitte else (float(p['PosX']), float(p['PosY']))
        w.writerow([ref, f"{px:.3f}mm", f"{py:.3f}mm", 'Top' if p['Side'] == 'top' else 'Bottom',
                    f'{rot:g}'])
        if not sure:
            pruefen.append(f'{ref} ({p["Package"]})')


def jlc(c):
    """Bestand und Teileklasse bei JLCPCB (jlcsearch, Spiegel der JLC-Teiledatenbank)."""
    for i in range(4):
        try:
            u = f'https://jlcsearch.tscircuit.com/api/search?q={c}&limit=5'
            for x in json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))['components']:
                if f"C{x['lcsc']}" == c:
                    return x
            return None
        except Exception:
            time.sleep(2 + 2 * i)
    return None


L = ['# JLCPCB-Bestückung (PCBA) der Hauptplatine', '',
     f'Erzeugt mit `python3 tools/jlc_pcba.py{" --tht" if WITH_THT else ""}` am {time.strftime("%Y-%m-%d")}. '
     'Teileklasse und Bestand bei JLC aus der JLC-Teiledatenbank (jlcsearch), Preise ohne Gewähr.', '',
     'Hochladen bei JLCPCB: `hauptplatine-gerber.zip` → PCB Assembly (Top, Standard) → BOM `hauptplatine-jlc-bom.csv`, '
     'CPL `hauptplatine-jlc-cpl.csv`. ' + ('J1, J6 und SW1 (THT) sind enthalten.' if WITH_THT else
     'Nicht enthalten: J1, J6, SW1 (Durchsteckteile, von Hand löten) und JP1 (Lötbrücke).'), '',
     '| LCSC | Wert | Referenzen | Bauform | Klasse | JLC-Lager | Preis USD |', '|---|---|---|---|---|--:|--:|']
ext = 0
for val, refs, fp, c in keep:
    x = jlc(c); time.sleep(0.2)
    if x:
        cls = 'Basic' if x.get('is_basic') else ('Preferred' if x.get('is_preferred') else 'Extended')
        ext += cls == 'Extended'
        L.append(f"| {c} | {val} | {' '.join(refs)} | {fp} | {cls} | {x.get('stock') if x.get('stock') is not None else '?'} | {x.get('price')} |")
    else:
        L.append(f'| {c} | {val} | {" ".join(refs)} | {fp} | ? | ? | ? |')
L += ['', f'**{len(keep)} Positionen, davon {ext} Extended** (JLC berechnet je Extended-Teil eine Rüstgebühr).', '',
      '„?“ beim Lager: Bestand unbekannt, bei JLC nachsehen. JLC bestückt aus dem eigenen Lager; fehlt ein Teil, '
      'lässt es sich dort vorbestellen (Global Sourcing / Parts Pre-order).', '',
      '**Drehung in der JLC-Vorschau prüfen.** Korrekturen nach Bauform: SOT-23 (+180), SOIC (+270), WS2812B (+180), '
      'Stiftleiste waagerecht (+270), JST ZH stehend (+180); nach JLC-Modell: RT9080, DW01A, USBLC6 (+270). '
      'J1/J6 stehen auf der Mitte der Pinreihe statt auf Pin 1. Abgeglichen mit der JLC-Vorschau vom 2026-12-08. '
      + ('Noch nicht gesehen oder unsicher: ' + ', '.join(pruefen) + '.' if pruefen else ''), '']
open('fertigung/JLC-PCBA.md', 'w').write('\n'.join(L))
print(f'{len(keep)} Positionen, {len(lcsc_of)} Bauteile, {ext} Extended; prüfen: {", ".join(pruefen)}')
