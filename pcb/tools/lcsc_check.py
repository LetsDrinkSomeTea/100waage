#!/usr/bin/env python3
"""Lagerbestand und Daten von LCSC-Teilen abfragen: lcsc_check.py C1525 C2838502 ..."""
import json, sys, urllib.request, time
for c in sys.argv[1:]:
    try:
        req = urllib.request.Request(f"https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={c}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r).get("result") or {}
    except Exception as e:
        print(f"{c:10} FEHLER {e}"); continue
    if not d:
        print(f"{c:10} nicht gefunden"); continue
    price = (d.get("productPriceList") or [{}])[0].get("productPrice", "?")
    print(f"{c:10} {d.get('stockNumber',0):>8}  {price!s:>8}$  {d.get('encapStandard','')[:14]:14} {d.get('productModel','')[:32]:32} {d.get('productIntroEn','')[:70]}")
    time.sleep(0.3)
