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
    (r'^TSOT-23', 270, True),          # RT9080 C841192: in der JLC-Vorschau 2026-12-08 geprüft
    (r'^SOIC-', 270, True),
    (r'^LED_WS2812B_PLCC4', 180, True),
]
# BT1, BZ1, D4/D5, J5, SW2, U6 ohne Korrektur richtig (JLC-Vorschau 2026-12-08). Für die THT-Teile zeigt JLC kein Modell.
CHECK = {'JST_ZH_B4B-ZR_1x04_P1.50mm_Vertical', 'PinSocket_1x06_P2.54mm_Horizontal', 'SW_Slide_SK12D07VG6_RightAngle'}


def corr(fp):
    for rx, d, sure in ROT:
        if re.search(rx, fp):
            return d, sure
    return 0, fp not in CHECK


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
        d, sure = corr(p['Package'])
        rot = (float(p['Rot']) + d) % 360
        w.writerow([ref, f"{float(p['PosX']):.3f}mm", f"{float(p['PosY']):.3f}mm", 'Top' if p['Side'] == 'top' else 'Bottom',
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
      '**Drehung in der JLC-Vorschau prüfen**, korrigiert sind SOT-23 (+180), TSOT-23 (+270), SOIC (+270) und WS2812B (+180); '
      'die übrigen SMD-Teile stimmen laut JLC-Vorschau vom 2026-12-08 ohne Korrektur. '
      + ('Ohne 3D-Modell bei JLC (Lage nach Bestückungsdruck): ' + ', '.join(pruefen) + '.' if pruefen else ''), '']
open('fertigung/JLC-PCBA.md', 'w').write('\n'.join(L))
print(f'{len(keep)} Positionen, {len(lcsc_of)} Bauteile, {ext} Extended; prüfen: {", ".join(pruefen)}')
