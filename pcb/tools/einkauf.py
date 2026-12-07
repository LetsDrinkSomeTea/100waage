#!/usr/bin/env python3
"""Einkaufsliste für N Geräte aus den BOMs beider Platinen (LCSC-Preise/Bestand live abgefragt).
Ausführen im Ordner pcb: python3 tools/einkauf.py [N]  ->  fertigung/lcsc-warenkorb.csv, fertigung/Einkaufsliste.md
Mengen: Bedarf x N, bei Kleinteilen (R/C/L, Preis < 0,02 $) mindestens 10 % Reserve, aufgerundet auf LCSC-Mindestmenge
und Bestellschritt."""
import csv, json, math, sys, time, urllib.request

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
rows = {}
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

with open('fertigung/lcsc-warenkorb.csv', 'w', newline='') as f:   # LCSC "BOM Tool": Spalten zuordnen
    w = csv.writer(f)
    w.writerow(['LCSC Part Number', 'Quantity', 'Manufacture Part Number', 'Comment'])
    for r in out:
        w.writerow([r['lcsc'], r['menge'], r['mpn'], f"{r['wert']} {r['refs']}"])

L = [f'# Einkaufsliste 100waage Rev. 2 – {N} Geräte', '',
     f'Stand {time.strftime("%Y-%m-%d")}, Preise und Bestand live von LCSC (USD, ohne Versand/Steuer). '
     'Erzeugt mit `python3 tools/einkauf.py`. Warenkorb zum Hochladen: `lcsc-warenkorb.csv` (LCSC → BOM Tool).', '',
     '## LCSC (SMD und Stecker, beide Platinen)', '',
     '| LCSC | Teil | Wert | Bauform | je Gerät | Bedarf | Kaufen | Preis | Summe | Lager | Referenzen |',
     '|---|---|---|---|--:|--:|--:|--:|--:|--:|---|']
for r in out:
    warn = ' ⚠' if r['lager'] < r['menge'] else ''
    L.append(f"| [{r['lcsc']}]({r['link']}) | {r['mpn']} | {r['wert']} | {r['fp']} | {r['pro']} | {r['bedarf']} | {r['menge']} | "
             f"{r['preis']:.4f} | {r['summe']:.2f} | {r['lager']}{warn} | {r['refs']} |")
L += ['', f'**Summe LCSC: ca. {total:.2f} USD** ({len(out)} Positionen)', '']
open('fertigung/Einkaufsliste.md', 'w').write('\n'.join(L) + '\n')
open('fertigung/.lcsc_summe', 'w').write(f'{total:.2f}')
print(f'{len(out)} Positionen, {total:.2f} USD')
for r in out:
    if r['lager'] < r['menge']: print('Lager knapp:', r['lcsc'], r['mpn'], r['lager'])
