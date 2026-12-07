"""JLC-DFM-Befunde beheben: Wärmefallen in den Kupferflächen, Vias weg von den Pads.

Ausführen im Ordner pcb (KiCad 10 aus Docker):
  docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/p -w /p kicad/kicad:10.0 \
      python3 tools/dfm_fix.py hauptplatine/hauptplatine.kicad_pcb [--check]

- Flächen mit thermal_gap 0 / thermal_bridge_width 0 bekommen echte Wärmefallen (Spalt 0,25, Steg 0,4).
  Pads mit eigener Einstellung (ESP-Massepad, TP4056-Massepad: massiv) bleiben, wie sie sind.
- Jedes Via muss mindestens VIA_PAD mm (Kupferkante zu Kupferkante) von jedem SMD-/THT-Pad entfernt sein,
  auch vom eigenen Netz. Sonst wird es auf die nächste freie Stelle verschoben; angeschlossene Leiterbahnen
  wandern mit. Ein Via ohne Leiterbahn im Pad bekommt eine kurze Bahn zum Pad.
- --check: nur berichten, nichts ändern.
"""
import math
import sys

import pcbnew

VIA_PAD = 0.20      # Via-Kante zu Pad-Kante, mm (JLC: < 0,1 "Danger", ab 0,15 "Good")
VIA_PAD_MIN = 0.15  # notfalls, wenn im Umkreis von 2 mm kein Platz für 0,2 mm ist
VIA_VIA = 0.25      # Via zu Via (Kante), mm
CLEAR = 0.20        # zu fremden Netzen (Bahnen, Pads, Vias), mm = Netzklasse
EDGE = 0.5          # zur Platinenkante, mm
GAP, BRIDGE = 0.25, 0.4

mm, MM = pcbnew.ToMM, pcbnew.FromMM
path = sys.argv[1]
check = '--check' in sys.argv
b = pcbnew.LoadBoard(path)
CU = [l for l in b.GetEnabledLayers().CuStack()]
OUTER = [pcbnew.F_Cu, pcbnew.B_Cu]

pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
padpoly = {}
for p in pads:
    for L in OUTER:
        if p.IsOnLayer(L):
            padpoly[(p.m_Uuid.AsString(), L)] = p.GetEffectivePolygon(L)


def via_pad_dist(pos, r, p, L):
    """Abstand Via-Kante zu Pad-Kante (negativ = Überlappung)."""
    poly = padpoly[(p.m_Uuid.AsString(), L)]
    if poly.Contains(pos):
        return -1.0
    return mm(int(poly.SquaredDistance(pos) ** 0.5 - r))


def worst_pad(v, pos=None):
    pos = pos or v.GetPosition()
    r = v.GetWidth(pcbnew.F_Cu) / 2
    worst = (99.0, None, None)
    for p in pads:
        if (p.GetPosition() - pos).EuclideanNorm() > MM(8):
            continue
        for L in OUTER:
            if p.IsOnLayer(L):
                d = via_pad_dist(pos, r, p, L)
                if d < worst[0]:
                    worst = (d, p, L)
    return worst


edge = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(edge, True)


def ok_position(v, pos, moved_tracks, need):
    r = v.GetWidth(pcbnew.F_Cu) / 2
    net = v.GetNetCode()
    if not edge.Contains(pos) or edge.Outline(0).SquaredDistance(pos, True) ** 0.5 < r + MM(EDGE):
        return False
    d, _, _ = worst_pad(v, pos)
    if d < need:
        return False
    for p in pads:  # fremde Netze, auch Innenlagen-Pads (THT)
        if p.GetNetCode() != net and (p.GetPosition() - pos).EuclideanNorm() < MM(8):
            for L in OUTER:
                if p.IsOnLayer(L) and via_pad_dist(pos, r, p, L) < CLEAR:
                    return False
    circ = pcbnew.SHAPE_CIRCLE(pos, int(r))
    for t in b.GetTracks():
        if t.m_Uuid == v.m_Uuid or t.m_Uuid.AsString() in {m.m_Uuid.AsString() for m, _ in moved_tracks}:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            gap = MM(VIA_VIA) if t.GetNetCode() == net else MM(CLEAR)
            if (t.GetPosition() - pos).EuclideanNorm() < r + t.GetWidth(pcbnew.F_Cu) / 2 + gap:
                return False
        elif t.GetNetCode() != net:
            if t.GetEffectiveShape(t.GetLayer()).Collide(circ, MM(CLEAR)):
                return False
    # neue Bahnstücke dürfen fremde Netze nicht berühren
    for t, end in moved_tracks:
        a = t.GetEnd() if end == 'start' else t.GetStart()
        seg = pcbnew.SHAPE_SEGMENT(a, pos, t.GetWidth())
        for o in b.GetTracks():
            if o.GetNetCode() == net or o.m_Uuid == t.m_Uuid:
                continue
            L = t.GetLayer()
            if o.Type() == pcbnew.PCB_VIA_T or o.GetLayer() == L:
                if o.GetEffectiveShape(L).Collide(seg, MM(CLEAR)):
                    return False
        for p in pads:
            if p.GetNetCode() != net and p.IsOnLayer(t.GetLayer()):
                if p.GetEffectiveShape(t.GetLayer()).Collide(seg, MM(CLEAR)):
                    return False
    return True


# 1. Wärmefallen
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    if z.GetThermalReliefGap() == 0 or z.GetThermalReliefSpokeWidth() == 0:
        print(f'Fläche {z.GetZoneName()}: Wärmefalle {GAP}/{BRIDGE} mm')
        if not check:
            z.SetThermalReliefGap(MM(GAP))
            z.SetThermalReliefSpokeWidth(MM(BRIDGE))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)

# 2. Vias
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
bad = 0
for v in vias:
    d, p, L = worst_pad(v)
    if d >= VIA_PAD:
        continue
    bad += 1
    old = v.GetPosition()
    tracks = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetNetCode() != v.GetNetCode():
            continue
        if t.GetStart() == old:
            tracks.append((t, 'start'))
        elif t.GetEnd() == old:
            tracks.append((t, 'end'))
    where = f'{p.GetParentFootprint().GetReference()}.{p.GetNumber()}'
    best = None
    for need in (VIA_PAD, VIA_PAD_MIN):
        for ring in range(1, 81):
            rr = MM(0.025 * ring)
            for k in range(48):
                a = 2 * math.pi * k / 48
                pos = pcbnew.VECTOR2I(int(old.x + rr * math.cos(a)), int(old.y + rr * math.sin(a)))
                if ok_position(v, pos, tracks, need):
                    best = pos
                    break
            if best:
                break
        if best or d >= VIA_PAD_MIN:
            break
    bridge = False
    if not best and d < VIA_PAD_MIN:
        # Bahnen liegen lassen, Via weiter weg setzen und mit einem Stück Bahn je Lage anbinden
        layers = sorted({t.GetLayer() for t, _ in tracks}) or [L]
        width = min([t.GetWidth() for t, _ in tracks] or [MM(0.3)])
        for ring in range(4, 121):
            rr = MM(0.025 * ring)
            for k in range(72):
                a = 2 * math.pi * k / 72
                pos = pcbnew.VECTOR2I(int(old.x + rr * math.cos(a)), int(old.y + rr * math.sin(a)))
                stubs = []
                for lay in layers:
                    t = pcbnew.PCB_TRACK(b); t.SetLayer(lay); t.SetWidth(width); t.SetNet(v.GetNet())
                    t.SetStart(old); t.SetEnd(pos)
                    stubs.append((t, 'end'))
                if ok_position(v, pos, stubs, VIA_PAD):
                    best, bridge = pos, stubs
                    break
            if best:
                break
    tag = f'Via {v.GetNetname():>14} ({mm(old.x):.2f},{mm(old.y):.2f}) {d:+.3f} mm an {where}'
    if not best and d < 0 and v.GetNetname() == 'GND' and all(t.GetLayer() == L for t, _ in tracks):
        print(tag, '-> entfernt (GND-Via im GND-Pad, Pad hängt an der Fläche)')
        if not check:
            b.Remove(v)
        continue
    if not best and d < VIA_PAD_MIN and v.GetWidth(pcbnew.F_Cu) > MM(0.5):
        w0 = v.GetWidth(pcbnew.F_Cu)
        v.SetWidth(MM(0.5))
        for ring in range(0, 41):
            rr = MM(0.025 * ring)
            for k in range(48 if ring else 1):
                a = 2 * math.pi * k / 48
                pos = pcbnew.VECTOR2I(int(old.x + rr * math.cos(a)), int(old.y + rr * math.sin(a)))
                if ok_position(v, pos, tracks, VIA_PAD_MIN):
                    best = pos
                    break
            if best:
                break
        if best:
            print(tag, f'-> Via 0,5 mm, ({mm(best.x):.2f},{mm(best.y):.2f})')
            if check:
                v.SetWidth(w0)
            else:
                for t, end in tracks:
                    (t.SetStart if end == 'start' else t.SetEnd)(best)
                v.SetPosition(best)
            continue
        v.SetWidth(w0)
    if bridge:
        print(tag, f'-> ({mm(best.x):.2f},{mm(best.y):.2f}) mit Anbindung auf {len(bridge)} Lage(n)')
        if not check:
            for t, _ in bridge:
                b.Add(t)
            v.SetPosition(best)
        continue
    if not best:
        print(tag, '-> KEINE freie Stelle')
        continue
    print(tag, f'-> ({mm(best.x):.2f},{mm(best.y):.2f}), {mm(int((best - old).EuclideanNorm())):.2f} mm verschoben,'
          f' {len(tracks)} Bahn(en)')
    if check:
        continue
    for t, end in tracks:
        (t.SetStart if end == 'start' else t.SetEnd)(best)
    v.SetPosition(best)
    if not tracks and d < 0:
        # Via saß im Pad ohne Bahn: kurze Bahn auf der Pad-Lage zum Pad
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(p.GetPosition()); t.SetEnd(best); t.SetWidth(MM(0.3))
        t.SetLayer(L); t.SetNet(v.GetNet())
        b.Add(t)

print(f'{bad} Vias zu nah an Pads')
if not check:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    # Pads, die mit Wärmefalle weniger als 2 Stege bekämen (eng umbaut), massiv anschließen
    for p in pads:
        if p.GetLocalZoneConnection() != pcbnew.ZONE_CONNECTION_INHERITED or p.GetNetname() != 'GND':
            continue
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetCode() != p.GetNetCode():
                continue
            for L in z.GetLayerSet().Seq():
                if not p.IsOnLayer(L) or L not in OUTER:
                    continue
                fill = z.GetFilledPolysList(L)
                # Ring im Spalt der Wärmefalle: dort liegen nur die Stege
                ring = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ring, L, MM(GAP - 0.05), MM(0.005), pcbnew.ERROR_INSIDE)
                inner = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(inner, L, MM(0.05), MM(0.005), pcbnew.ERROR_OUTSIDE)
                ring.BooleanSubtract(inner)
                ring.BooleanIntersection(fill)
                if ring.OutlineCount() < 2 and p.GetLocalZoneConnection() != pcbnew.ZONE_CONNECTION_FULL:
                    print(f'{p.GetParentFootprint().GetReference()}.{p.GetNumber()}: zu wenig Stege, massiv angeschlossen')
                    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
