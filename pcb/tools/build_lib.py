#!/usr/bin/env python3
"""Baut die gemeinsame Projektbibliothek pcb/lib/ (waage.kicad_sym, waage.pretty, 3dmodels).

Quellen: Stock-Bibliotheken von KiCad 10 ($KICAD_STOCK, Standard ~/opt/kicad-stock, aus dem Docker-Image kicad/kicad:10.0),
eingebettete Symbole/Footprints des alten Projekts und easyeda2kicad-Exporte (LCSC).
Einmalig ausgeführt; danach wird die Bibliothek direkt gepflegt.
"""
import copy
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Str, Sym, dumps, find, findall, load, loads, prop, save  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
LIB = os.path.join(PCB, 'lib')
STOCK_FP = os.path.join(os.path.expanduser(os.environ.get('KICAD_STOCK', '~/opt/kicad-stock')), 'footprints')
EE = sys.argv[1] if len(sys.argv) > 1 else None  # easyeda2kicad-Ausgabe (Ordner mit ee.pretty, ee.3dshapes)

STOCK = [
    'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric', 'Capacitor_SMD:C_0805_2012Metric',
    'Inductor_SMD:L_0805_2012Metric', 'LED_SMD:LED_0603_1608Metric', 'Diode_SMD:D_SOD-123',
    'Package_TO_SOT_SMD:SOT-23', 'Package_TO_SOT_SMD:SOT-23-6', 'Package_TO_SOT_SMD:TSOT-23-5', 'Package_TO_SOT_SMD:SOT-23-5',
    'Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias', 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',
    'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A',
    'Connector_JST:JST_ZH_B4B-ZR_1x04_P1.50mm_Vertical', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical',
    'Jumper:SolderJumper-2_P1.3mm_Bridged2Bar_Pad1.0x1.5mm',
    'Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical',
    'Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical',
    'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Horizontal',
    'LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm', 'TestPoint:TestPoint_Pad_D1.5mm',
    'MountingHole:MountingHole_2.7mm_M2.5',
]

TTP223 = '''(symbol "TTP223"
  (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at -7.62 8.89 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Value" "TTP223" (at 1.27 8.89 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Footprint" "waage:SOT-23-6" (at 0 -12.7 0) (hide yes) (effects (font (size 1.27 1.27))))
  (property "Datasheet" "https://www.lcsc.com/datasheet/C42422127.pdf" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
  (property "Description" "1-Kanal kapazitiver Touch-Sensor, 2-5.5 V. AHLB=0: Ausgang aktiv high, TOG=0: Taster-Modus" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
  (property "ki_keywords" "touch capacitive TTP223" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
  (property "ki_fp_filters" "SOT?23*" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
  (symbol "TTP223_0_1"
    (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "TTP223_1_1"
    (pin output line (at 10.16 0 180) (length 2.54) (name "Q" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at 0 -10.16 90) (length 2.54) (name "VSS" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
    (pin input line (at -10.16 2.54 0) (length 2.54) (name "I" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
    (pin input line (at -10.16 -2.54 0) (length 2.54) (name "AHLB" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at 0 10.16 270) (length 2.54) (name "VDD" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
    (pin input line (at -10.16 -5.08 0) (length 2.54) (name "TOG" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27))))))
  (embedded_fonts no))'''

# Touch-Fläche: rundes Kupferpad, Lötstopp offen gelassen = nein (unter Lack, damit Glas/Kunststoff davor
# isoliert ist). Massering auf der Rückseite übernimmt das Layout (Schraffur-Zone).
TOUCHPAD = '''(footprint "TouchPad_D12mm"
  (version 20241229) (generator "pcbnew") (generator_version "10.0") (layer "F.Cu")
  (descr "Kapazitive Touch-Fläche, 12 mm, unter Lötstopplack. Keine Masse direkt dahinter (Keepout im Layout).")
  (tags "touch capacitive pad")
  (property "Reference" "REF**" (at 0 -7.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "TouchPad_D12mm" (at 0 7.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr smd exclude_from_pos_files exclude_from_bom)
  (fp_circle (center 0 0) (end 6.5 0) (stroke (width 0.12) (type solid)) (fill no) (layer "F.SilkS"))
  (fp_circle (center 0 0) (end 7 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
  (pad "1" smd circle (at 0 0) (size 12 12) (layers "F.Cu") (zone_connect 0))
  (zone (net 0) (net_name "") (layers "B.Cu" "In1.Cu" "In2.Cu") (name "touch_keepout") (hatch edge 0.5)
    (connect_pads (clearance 0))
    (min_thickness 0.25)
    (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))
    (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))
    (polygon (pts (xy -6 0) (xy -4.243 -4.243) (xy 0 -6) (xy 4.243 -4.243) (xy 6 0) (xy 4.243 4.243) (xy 0 6) (xy -4.243 4.243))))
  (embedded_fonts no))'''


def main():
    os.makedirs(os.path.join(LIB, 'waage.pretty'), exist_ok=True)
    os.makedirs(os.path.join(LIB, '3dmodels'), exist_ok=True)
    haupt = os.path.join(PCB, 'hauptplatine')

    # --- Symbole ---
    sch = load(os.path.join(haupt, 'hauptplatine.kicad_sch'))
    emb = {s[1]: s for s in findall(find(sch, 'lib_symbols'), 'symbol')}
    out = [Sym('kicad_symbol_lib'), [Sym('version'), Sym('20251024')], [Sym('generator'), Str('kicad_symbol_editor')],
           [Sym('generator_version'), Str('10.0')]]
    for full, name, fp in [('PCM_Espressif:ESP32-C3-MINI-1', 'ESP32-C3-MINI-1', 'waage:ESP32-C3-MINI-1'),
                           ('FS8205A:FS8205A', 'FS8205A', 'waage:SOT-23-6')]:
        s = copy.deepcopy(emb[full])
        s[1] = Str(name)
        prop(s, 'Footprint')[2] = Str(fp)
        out.append(s)
    out.append(loads(TTP223))
    save(os.path.join(LIB, 'waage.kicad_sym'), out)

    # --- Footprints ---
    pretty = os.path.join(LIB, 'waage.pretty')
    for ident in STOCK:
        lib, name = ident.split(':')
        shutil.copy(os.path.join(STOCK_FP, lib + '.pretty', name + '.kicad_mod'), pretty)
    # ESP32-C3-MINI-1: Espressif-Footprint, wie er im alten Layout eingebettet ist
    pcb = load(os.path.join(haupt, 'hauptplatine.kicad_pcb'))
    for fp in findall(pcb, 'footprint'):
        if fp[1] == 'PCM_Espressif:ESP32-C3-MINI-1':
            fp = copy.deepcopy(fp)
            fp[1] = Str('ESP32-C3-MINI-1')
            for key in ('at', 'uuid', 'path', 'sheetname', 'sheetfile'):
                e = find(fp, key)
                if e and key == 'at':
                    e[1:] = [Sym('0'), Sym('0')]
                elif e:
                    fp.remove(e)
            for p in findall(fp, 'property'):
                if p[1] in ('Reference',):
                    p[2] = Str('REF**')
                elif p[1] == 'Value':
                    p[2] = Str('ESP32-C3-MINI-1')
                elif p[1] not in ('Footprint', 'Datasheet', 'Description'):
                    fp.remove(p)
            for pad in findall(fp, 'pad'):
                for k in ('net', 'uuid', 'pinfunction', 'pintype'):
                    e = find(pad, k)
                    if e:
                        pad.remove(e)
            fp.insert(2, [Sym('version'), Sym('20241229')])
            save(os.path.join(pretty, 'ESP32-C3-MINI-1.kicad_mod'), fp)
            break
    # Buzzer (BiFi.pretty des alten Projekts)
    shutil.copy(os.path.join(haupt, 'BiFi.pretty', 'BUZ-SMD_4P-L8.5-W8.5-P8.50-BR.kicad_mod'), pretty)
    # Batteriehalter BH-AAA-B5BA021 (C7525446) und 3D-Modelle aus easyeda2kicad
    if EE:
        src = os.path.join(EE, 'ee.pretty', 'BAT-SMD_BH-AAA-B5BA021.kicad_mod')
        t = open(src, encoding='utf-8').read()
        t = re.sub(r'\(model "[^"]*/([^"/]+)"', r'(model "${KIPRJMOD}/../lib/3dmodels/\1"', t).replace('.wrl"', '.step"')
        t = t.replace('easyeda2kicad:', '')
        open(os.path.join(pretty, 'BAT-SMD_BH-AAA-B5BA021.kicad_mod'), 'w', encoding='utf-8').write(t)
        for f in ('BAT-SMD_BH-AAA-B5BA021.step',):
            shutil.copy(os.path.join(EE, 'ee.3dshapes', f), os.path.join(LIB, '3dmodels'))
    open(os.path.join(pretty, 'TouchPad_D12mm.kicad_mod'), 'w', encoding='utf-8').write(TOUCHPAD + '\n')
    print('ok')


if __name__ == '__main__':
    main()
