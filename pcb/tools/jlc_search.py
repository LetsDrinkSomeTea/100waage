#!/usr/bin/env python3
"""Kandidaten über jlcsearch.tscircuit.com (JLC-Katalog) suchen: jlc_search.py "WS2812B" [package]
Den LCSC-Bestand danach mit lcsc_check.py prüfen."""
import json, sys, urllib.request, urllib.parse
q = {"search": sys.argv[1], "limit": 40}
if len(sys.argv) > 2: q["package"] = sys.argv[2]
req = urllib.request.Request("https://jlcsearch.tscircuit.com/components/list.json?" + urllib.parse.urlencode(q),
                             headers={"User-Agent": "Mozilla/5.0"})
for c in sorted(json.load(urllib.request.urlopen(req, timeout=30))["components"], key=lambda c: -c["stock"])[:15]:
    print(f"C{c['lcsc']:<9} {c['stock']:>8} {'B' if c['is_basic'] else ' '} {c['package'][:16]:16} {c['mfr'][:30]:30} {c['description'][:70]}")
