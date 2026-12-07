#!/usr/bin/env python3
"""Bambu-Studio-Systemprofile (Drucker, Prozess, Filament) samt 'inherits'-Kette zu vollständigen JSONs auflösen,
damit die Kommandozeile von Bambu Studio damit slicen kann.
python3 bambu_presets.py <BBL-Profilordner> <ausgabeordner> "<Name>" ["<Name>" ...]"""
import json, os, sys

root, out = sys.argv[1], sys.argv[2]
idx = {}
for kind in ('machine', 'process', 'filament'):
    for dp, _, fs in os.walk(os.path.join(root, kind)):
        for f in fs:
            if f.endswith('.json'):
                try:
                    d = json.load(open(os.path.join(dp, f)))
                except Exception:
                    continue
                if 'name' in d:
                    idx.setdefault(d['name'], (kind, d))


def flat(name):
    kind, d = idx[name]
    base = flat(d['inherits'])[1] if d.get('inherits') else {}
    m = dict(base); m.update(d); m.pop('inherits', None)
    return kind, m


os.makedirs(out, exist_ok=True)
for n in sys.argv[3:]:
    kind, d = flat(n)
    d['from'] = 'system' if kind != 'process' else d.get('from', 'system')
    p = os.path.join(out, f'{kind}_{n.replace(" ", "_").replace("@", "")}.json')
    json.dump(d, open(p, 'w'), indent=1)
    print(p, kind, d.get('printable_area', ''), d.get('layer_height', ''), d.get('nozzle_temperature', ''))
