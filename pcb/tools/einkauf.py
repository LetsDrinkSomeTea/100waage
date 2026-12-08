#!/usr/bin/env python3
"""Einkaufsliste für N Geräte aus den BOMs beider Platinen (LCSC-Preise/Bestand live abgefragt).
Ausführen im Ordner pcb: python3 tools/einkauf.py [N]  ->  fertigung/lcsc-warenkorb.csv, fertigung/Einkaufsliste.md
Mengen: Bedarf x N, bei Kleinteilen (R/C/L, Preis < 0,02 $) mindestens 10 % Reserve, aufgerundet auf LCSC-Mindestmenge
und Bestellschritt."""
import csv, json, math, sys, time, urllib.request

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
rows = {}
EXTRA = """## JLCPCB: Platinen und Schablone (ohne Bestückung)

| Teil | Datei | Einstellungen |
|---|---|---|
| Hauptplatine | `hauptplatine-gerber.zip` | 4 Lagen, 85 x 60 mm, 1,6 mm FR-4, Stack-up JLC04161H-7628 (Standard), **ENIG** (eben für USB-C mit 0,5 mm Raster und die Pads unter dem ESP-Modul), {n} Stück, Mindestbohrung 0,3 mm / Leiterbahn 0,15 mm (Standard ohne Aufpreis) |
| Front-Platine | `frontplatine-gerber.zip` | 2 Lagen, 85 x 17,5 mm, **1,6 mm** (Maß geht in die Steckverbindung ein), HASL bleifrei reicht (nur Stiftleisten), {n} Stück |
| Schablone | aus `hauptplatine-gerber.zip` (F_Paste) | "Stencil", nur Oberseite, ohne Rahmen, 0,12 mm, Größe "customized" klein (spart Versand) |

Beide Platinen: **Mark on PCB → 2D-Barcode, "Specify a location"**. Dafür hat jede Platine auf der Rückseite ein weißes Feld 8 × 8 mm (Hauptplatine unten auf der Massefläche, Front-Platine neben dem Titel). Übrige Optionen Standard (Via-Abdeckung tented, Flying-Probe-Test, Einzelplatinen).

Die Front-Platine braucht keine Schablone (nur die SMD-Stiftleiste J1, von Hand gelötet).
Hilfe beim Bestücken: `hauptplatine_ibom.html` (interaktive Stückliste, im Browser öffnen, Teile abhaken).
Löten: Paste mit der Schablone auftragen, bestücken, auf einer **Hotplate** (oder mit Heißluft) aufschmelzen. Das ESP-Modul
(Pads unten) und das Massepad des TP4056 gehen nicht mit dem Lötkolben. Danach J1, J6 und SW1 von Hand.
JP1 bleibt offen (10 Messungen/s); nur für 80/s mit Lötzinn brücken.

## Sonstiges (nicht bei LCSC), für {n} Geräte

| Menge | Teil | Hinweis |
|--:|---|---|
| {n} | OLED-Modul 0,91" 128x32 I2C (SSD1306 oder SSD1315), 4 Pins | Pinfolge **GND VCC SCL SDA** (es gibt Module mit VCC/GND vertauscht – nicht nehmen) |
| {n2} | TTP223-Touchmodul ca. 11 x 15 mm, 3 Pins, mit gerader Stiftleiste 1x3 (liegt meist bei) | Pinfolge **von der Bauteilseite gesehen (Pins oben) GND I/O VCC** – vor dem Einlöten prüfen. Lötbrücken A/B offen lassen. Sitzt **vorn** auf der Front-Platine: Sensorseite nach außen, Bauteilseite zur Platine, die Kunststoffleiste der Stiftleiste (2,5 mm) ist der Abstandshalter; Stifte vorn bündig kürzen |
| {n} | Wägezelle CZL-611RD 75 x 12,7 x 12,7 mm, 4x M4 (Löcher 5,5 / 15,5 mm vom Ende), **3 kg** (2 kg geht auch) | Halbe/Krügle wiegen voll bis ~1,2 kg – 1-kg-Zellen reichen nicht. Lager: 15 Stk CZL-611RD (Nennlast am Etikett prüfen) |
| {n} | Li-Ion-Akku 10440 (AAA-Größe), 3,7 V, ~350 mAh, flacher Pluspol | Schutzschaltung ist auf der Platine (DW01A/FS8205A) |
| {n} | JST-ZH-1,5-mm-Kabel 4-polig, einseitig vorgecrimpt, ~10 cm | Wägezelle an J6 (Stiftleiste B4B-ZR ist in der LCSC-Liste). J6 Pin 1 grün A+, 2 weiß A-, 3 schwarz E- (GND), 4 rot E+ (Adern der Zelle an das Kabel löten, Schrumpfschlauch) |
| {n2} | Schraube M2,5 x 5 für Kunststoff (Torx/PZ, selbstschneidend), z. B. "PT 2,5x5" oder Blechschraube 2,2 x 6,5 | Hauptplatine auf die Dome (Kernloch 2,2 mm) |
| {n2} | Schraube M4 x 10, Linsenkopf ISO 7380 (Innensechskant) | Boden -> festes Ende der Wägezelle |
| {n2} | Schraube M4 x 6, Linsenkopf ISO 7380 | Deckel -> freies Ende der Wägezelle (Kopf liegt unter der TPU-Auflage) |
| {n4} | Gummifüße selbstklebend Ø 8 mm, ~2 mm hoch | Mulden Ø 9 im Boden |

## Filament (Bambu, pro Gerät, Gehäuse Rev. 3)

Mengen grob aus dem Modellvolumen geschätzt; genau zeigt es Bambu Studio beim Slicen.

| Teil | Filament | Menge |
|---|---|--:|
| Wanne | PLA Wood Walnuss | ~30 g |
| Deckel | PLA Translucent (Lavender) | ~25 g |
| Auflage | TPU for AMS Schwarz | ~6 g |
"""
for b in ('hauptplatine', 'frontplatine'):
    for r in csv.DictReader(open(f'{b}/{b}_bom.csv')):
        if not r['LCSC'] or r['DNP']:
            continue
        e = rows.setdefault(r['LCSC'], {'refs': [], 'wert': r['Wert'], 'fp': r['Footprint'].split(':')[-1], 'n': 0})
        e['refs'] += [f'{b[0].upper()}:{x}' for x in r['Referenz'].split(',')]
        e['n'] += int(r['Anzahl'])

def info(c):
    req = urllib.request.Request(f'https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={c}', headers={'User-Agent': 'Mozilla/5.0'})
    for i in range(5):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=30))['result']
            if d:
                return d
        except Exception:
            pass
        time.sleep(2 + 3 * i)
    raise SystemExit(f'LCSC antwortet nicht für {c}')

out, total = [], 0.0
for c, e in rows.items():
    d = info(c); time.sleep(0.3)
    need = e['n'] * N
    ladder = d['productPriceList'] or [{'ladder': 1, 'usdPrice': 0}]
    cheap = float(ladder[-1]['usdPrice']) < 0.02
    want = max(need, math.ceil(need * 1.1)) if cheap else need
    step = d.get('split') or 1
    qty = max(d.get('minBuyNumber') or 1, math.ceil(want / step) * step)
    price = [float(l['usdPrice']) for l in ladder if l['ladder'] <= qty][-1]
    sub = qty * price; total += sub
    out.append(dict(lcsc=c, mpn=d['productModel'], hersteller=d['brandNameEn'], wert=e['wert'], fp=e['fp'],
                    pro=e['n'], bedarf=need, menge=qty, preis=price, summe=sub, lager=d['stockNumber'],
                    refs=' '.join(e['refs']), basic=d.get('smtLabel'), link=f'https://www.lcsc.com/product-detail/{c}.html'))
out.sort(key=lambda r: r['refs'])

with open('fertigung/lcsc-bom-1-waage.csv', 'w', newline='') as f:   # Mengen für genau ein Gerät
    w = csv.writer(f)
    w.writerow(['LCSC Part Number', 'Quantity', 'Manufacture Part Number', 'Comment'])
    for r in out:
        w.writerow([r['lcsc'], r['pro'], r['mpn'], f"{r['wert']} {r['refs']}"])

with open('fertigung/lcsc-warenkorb.csv', 'w', newline='') as f:   # LCSC "BOM Tool": Spalten zuordnen
    w = csv.writer(f)
    w.writerow(['LCSC Part Number', 'Quantity', 'Manufacture Part Number', 'Comment'])
    for r in out:
        w.writerow([r['lcsc'], r['menge'], r['mpn'], f"{r['wert']} {r['refs']}"])

L = [f'# Einkaufsliste 100waage Rev. 2 – {N} Geräte', '',
     f'Stand {time.strftime("%Y-%m-%d")}, Preise und Bestand live von LCSC (USD, ohne Versand/Steuer). '
     'Erzeugt mit `python3 tools/einkauf.py`. Warenkorb zum Hochladen: `lcsc-warenkorb.csv` (LCSC → BOM Tool), '
     'für ein einzelnes Gerät `lcsc-bom-1-waage.csv`. Alternative: Bestückung bei JLCPCB, siehe `JLC-PCBA.md`.', '',
     '## LCSC (SMD und Stecker, beide Platinen)', '',
     '| LCSC | Teil | Wert | Bauform | je Gerät | Bedarf | Kaufen | Preis | Summe | Lager | Referenzen |',
     '|---|---|---|---|--:|--:|--:|--:|--:|--:|---|']
for r in out:
    warn = ' ⚠' if r['lager'] < r['menge'] else ''
    L.append(f"| [{r['lcsc']}]({r['link']}) | {r['mpn']} | {r['wert']} | {r['fp']} | {r['pro']} | {r['bedarf']} | {r['menge']} | "
             f"{r['preis']:.4f} | {r['summe']:.2f} | {r['lager']}{warn} | {r['refs']} |")
L += ['', f'**Summe LCSC: ca. {total:.2f} USD** ({len(out)} Positionen)', '', EXTRA.format(n=N, n2=2 * N, n3=3 * N, n4=4 * N)]
open('fertigung/Einkaufsliste.md', 'w').write('\n'.join(L) + '\n')
print(f'{len(out)} Positionen, {total:.2f} USD')
for r in out:
    if r['lager'] < r['menge']: print('Lager knapp:', r['lcsc'], r['mpn'], r['lager'])
