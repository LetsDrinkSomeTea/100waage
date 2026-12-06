#!/usr/bin/env python3
"""Rev. 2 der Hauptplatine: einmaliger Umbau des Schaltplans aus PR #21.

- Footprints aus der Projektbibliothek waage (pcb/lib), 0402 -> 0603, LCSC-Nummern mit Lagerbestand
- HX711: SOP-16 (1,27 mm) statt SSOP-16
- ESP32-C3-MINI-1-H4 (N4 nicht lieferbar)
- Front-Stecker J1: 1x6 Buchse (3V3, SDA, SCL, TOUCH_L, TOUCH_R, GND)
- neuer Unterplan "status": Ladestatus mit 10k in Reihe (Issue #13), 2x WS2812B, Testpunkt DBG_TX
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Str, Sym, find, findall, load, prop, save, walk  # noqa: E402
from schlib import (U, ensure_lib_symbol, sync_lib_symbols, finish_sheet_file, glabel, junction, lib_symbol, n,  # noqa: E402
                    new_sheet_file, no_connect, pin_end, rect, symbol, text, wire)

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hauptplatine')
PROJECT = 'hauptplatine'

# Wert -> LCSC (0603 wenn nicht anders angegeben)
R_LCSC = {'10k': 'C25804', '5k1': 'C23186', '1k': 'C21190', '100': 'C22775', '470k': 'C23178',
          '100k': 'C25803', '470': 'C23179', '8.2K': 'C25981', '1M': 'C22935'}
C_LCSC = {'100nF': 'C1591', '1uF': 'C15849', '10uF': 'C15850', '22uF': 'C45783'}
FIXED = {  # Referenz -> (Wert, Footprint, LCSC); None = unverändert
    'U6': ('ESP32-C3-MINI-1-H4', 'ESP32-C3-MINI-1', 'C2934569'),
    'U1': (None, 'TSOT-23-5', 'C841192'),
    'U2': (None, 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias', 'C725790'),
    'U3': (None, 'SOT-23-6', 'C351410'),
    'U5': (None, 'SOIC-16_3.9x9.9mm_P1.27mm', 'C6705483'),
    'U7': (None, 'SOT-23-6', 'C7519'),
    'Q1': (None, 'SOT-23-6', 'C2830320'),
    'Q2': ('MMBT5551', 'SOT-23', 'C2145'),
    'Q4': (None, 'SOT-23', 'C8326'),
    'Q5': (None, 'SOT-23', 'C15127'),
    'Q6': (None, 'SOT-23', 'C15127'),
    'D2': (None, 'LED_0603_1608Metric', 'C2286'),
    'D3': (None, 'LED_0603_1608Metric', 'C965804'),
    'D4': (None, 'D_SOD-123', 'C81598'),
    'D5': (None, 'D_SOD-123', 'C8598'),
    'FB1': ('120R@100MHz', 'L_0805_2012Metric', 'C304323'),
    'J5': (None, 'USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'C165948'),
    'J6': (None, 'JST_ZH_B4B-ZR_1x04_P1.50mm_Vertical', 'C157997'),
    'JP1': (None, 'SolderJumper-2_P1.3mm_Bridged2Bar_Pad1.0x1.5mm', ''),
    'SW1': ('On/Off', 'JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical', 'C158012'),
    'SW2': (None, 'SW_Push_1P1T_XKB_TS-1187A', 'C318884'),
    'BT1': ('10440 Li-Ion', 'BAT-SMD_BH-AAA-B5BA021', 'C7525446'),
    'BZ1': (None, 'BUZ-SMD_4P-L8.5-W8.5-P8.50-BR', 'C94599'),
}
LIB_RENAME = {'PCM_Espressif:ESP32-C3-MINI-1': 'waage:ESP32-C3-MINI-1', 'FS8205A:FS8205A': 'waage:FS8205A'}


def setp(sym, name, value):
    p = prop(sym, name)
    if p is None:
        at = find(sym, 'at')
        p = [Sym('property'), Str(name), Str(value), [Sym('at'), at[1], at[2], Sym('0')], [Sym('hide'), Sym('yes')],
             [Sym('show_name'), Sym('no')], [Sym('do_not_autoplace'), Sym('no')],
             [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]]]]
        sym.insert(len(sym) - len([e for e in sym if isinstance(e, list) and e[0] in ('pin', 'instances')]), p)
    p[2] = Str(value)


def update_parts(sch):
    for sym in findall(sch, 'symbol'):
        lid = find(sym, 'lib_id')
        if lid[1] in LIB_RENAME:
            lid[1] = Str(LIB_RENAME[lid[1]])
        ref = prop(sym, 'Reference')[2]
        if ref.startswith('#'):
            continue
        val = prop(sym, 'Value')[2]
        fp = prop(sym, 'Footprint')[2]
        if ref in FIXED:
            v, f, l = FIXED[ref]
            if v:
                setp(sym, 'Value', v)
            setp(sym, 'Footprint', 'waage:' + f)
            setp(sym, 'LCSC', l)
        elif ref.startswith('R'):
            setp(sym, 'Footprint', 'waage:R_0603_1608Metric')
            setp(sym, 'LCSC', R_LCSC[val])
        elif ref.startswith('C'):
            big = val in ('10uF', '22uF')
            setp(sym, 'Footprint', 'waage:' + ('C_0805_2012Metric' if big else 'C_0603_1608Metric'))
            setp(sym, 'LCSC', C_LCSC[val])
        else:
            print('unbehandelt:', ref, val, fp)
    ls = find(sch, 'lib_symbols')
    for s in findall(ls, 'symbol'):
        if s[1] in LIB_RENAME:
            s[1] = Str(LIB_RENAME[s[1]])


def in_box(pt, box):
    return box[0] <= pt[0] <= box[2] and box[1] <= pt[1] <= box[3]


def rebuild_front_header(sch, root):
    """Alten 2x05-Stecker samt Labels entfernen, 1x06-Buchse setzen."""
    box = (180, 105, 211, 123)
    keep = []
    for e in sch:
        if isinstance(e, list) and e and e[0] in ('global_label', 'label', 'junction', 'no_connect'):
            at = find(e, 'at')
            if in_box((float(at[1]), float(at[2])), box):
                continue
        if isinstance(e, list) and e and e[0] == 'wire':
            pts = [(float(p[1]), float(p[2])) for p in findall(find(e, 'pts'), 'xy')]
            if any(in_box(p, box) for p in pts):
                continue
        if isinstance(e, list) and e and e[0] == 'symbol':
            at = find(e, 'at')
            ref = prop(e, 'Reference')[2]
            if ref == 'J1' or (ref.startswith('#PWR') and in_box((float(at[1]), float(at[2])), box)):
                continue
        keep.append(e)
    sch[:] = keep
    sock = ensure_lib_symbol(sch, lib_symbol('Connector:Conn_01x06_Socket'))
    at = (196.85, 111.76)
    sch.append(symbol(sock, 'J1', 'Front 1x06', at, footprint='waage:PinSocket_1x06_P2.54mm_Vertical',
                      lcsc='C40877', project=PROJECT, path='/' + root, ref_off=(-1.27, -8.89), val_off=(-1.27, 11.43)))
    p = {i: pin_end(sock, at, i) for i in range(1, 7)}
    for i, name in ((2, 'DP_SDA'), (3, 'DP_SCK'), (4, 'TOUCH_L'), (5, 'TOUCH_R')):
        sch.append(glabel(name, p[i], 180))
    v33 = ensure_lib_symbol(sch, lib_symbol('power:+3V3'))
    gnd = ensure_lib_symbol(sch, lib_symbol('power:GND'))
    a = (p[1][0] - 5.08, p[1][1])
    sch.append(wire(p[1], a))
    sch.append(symbol(v33, '#PWR60', '+3V3', a, project=PROJECT, path='/' + root, ref_off=(0, -6.35), val_off=(0, -3.81)))
    b = (p[6][0] - 5.08, p[6][1])
    sch.append(wire(p[6], b))
    sch.append(symbol(gnd, '#PWR61', 'GND', b, project=PROJECT, path='/' + root, ref_off=(0, 6.35), val_off=(0, 3.81)))
    flg = ensure_lib_symbol(sch, lib_symbol('power:PWR_FLAG'))  # GND hatte kein PWR_FLAG
    c = (b[0] - 5.08, b[1])
    sch.append(wire(b, c))
    sch.append(symbol(flg, '#FLG05', 'PWR_FLAG', c, project=PROJECT, path='/' + root, ref_off=(0, -6.35), val_off=(0, -3.81)))


def rename_io_labels(sch):
    """Am ESP: CHRG/STDBY -> CHRG_IO/STDBY_IO (Widerstände sitzen im Unterplan status)."""
    for gl in findall(sch, 'global_label'):
        at = find(gl, 'at')
        if gl[1] in ('CHRG', 'STDBY') and float(at[2]) > 100:
            gl[1] = Str(gl[1] + '_IO')
        if gl[1] == 'DBG_TX':
            pass


def swap_switch(sch):
    sw = lib_symbol('Switch:SW_SPST')
    ls = find(sch, 'lib_symbols')
    for i, s in enumerate(ls):
        if isinstance(s, list) and s[0] == 'symbol' and s[1] == 'Switch:SW_DPST_x2':
            ls[i] = sw
    for sym in findall(sch, 'symbol'):
        if find(sym, 'lib_id')[1] == 'Switch:SW_DPST_x2':
            find(sym, 'lib_id')[1] = Str('Switch:SW_SPST')
            setp(sym, 'Description', 'Externer Ein/Aus-Schalter (Kabel an XH-Stecker)')
            find(sym, 'in_bom')[1] = Sym('yes')  # der XH-Stecker wird bestückt
            for pin in findall(sym, 'pin'):
                if pin[1] in ('3', '4'):
                    sym.remove(pin)


def add_status_sheet(sch, root):
    sheet_uuid = U()
    sh = [Sym('sheet'), [Sym('at'), n(256.54), n(146.05)], [Sym('size'), n(25.4), n(12.7)],
          [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
          [Sym('dnp'), Sym('no')], [Sym('fields_autoplaced'), Sym('yes')],
          [Sym('stroke'), [Sym('width'), n(0.1524)], [Sym('type'), Sym('solid')]],
          [Sym('fill'), [Sym('color'), 0, 0, 0, 0]], [Sym('uuid'), sheet_uuid],
          [Sym('property'), Str('Sheetname'), Str('status'), [Sym('at'), n(256.54), n(145.3384), 0],
           [Sym('show_name'), Sym('no')], [Sym('do_not_autoplace'), Sym('no')],
           [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]], [Sym('justify'), Sym('left'), Sym('bottom')]]],
          [Sym('property'), Str('Sheetfile'), Str('status.kicad_sch'), [Sym('at'), n(256.54), n(159.3346), 0],
           [Sym('show_name'), Sym('no')], [Sym('do_not_autoplace'), Sym('no')],
           [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]], [Sym('justify'), Sym('left'), Sym('top')]]],
          [Sym('instances'), [Sym('project'), Str(PROJECT), [Sym('path'), Str('/' + root), [Sym('page'), Str('4')]]]]]
    idx = max(i for i, e in enumerate(sch) if isinstance(e, list) and e and e[0] == 'sheet') + 1
    sch.insert(idx, sh)
    return str(sheet_uuid)


def build_status(root, sheet_uuid):
    path = '/' + root + '/' + sheet_uuid
    s = new_sheet_file()
    R = ensure_lib_symbol(s, lib_symbol('Device:R'))
    C = ensure_lib_symbol(s, lib_symbol('Device:C'))
    LED = ensure_lib_symbol(s, lib_symbol('LED:WS2812B'))
    TP = ensure_lib_symbol(s, lib_symbol('Connector:TestPoint'))
    GND = ensure_lib_symbol(s, lib_symbol('power:GND'))
    pw = [0]

    def gnd(at):
        pw[0] += 1
        s.append(symbol(GND, '#PWR%d' % (100 + pw[0]), 'GND', at, project=PROJECT, path=path,
                        ref_off=(0, 6.35), val_off=(0, 3.81)))

    def res(ref, val, at, rot=90, lcsc=None):
        s.append(symbol(R, ref, val, at, rot, footprint='waage:R_0603_1608Metric', lcsc=lcsc or R_LCSC_ALL[val],
                        project=PROJECT, path=path,
                        ref_off=(0, -2.54) if rot == 90 else (2.54, -1.27),
                        val_off=(0, 2.54) if rot == 90 else (2.54, 1.27)))
        return pin_end(R, at, 1, rot), pin_end(R, at, 2, rot)

    # --- Ladestatus (Issue #13) ---
    s.append(text('Ladestatus TP4056 (Issue #13)\n'
                  'CHRG/STDBY sind Open-Drain; die Status-LEDs ziehen sie auf ~5 V.\n'
                  '10k in Reihe begrenzen den Strom in den GPIO, 1M zieht ohne USB sicher auf 0.\n'
                  'GPIO ohne internen Pull-up lesen:  CHRG_IO/STDBY_IO = 0/1 laedt, 1/0 voll, 0/0 kein USB.',
                  (25.4, 22.86)))
    for i, (name, ref_s, ref_p) in enumerate((('CHRG', 'R23', 'R25'), ('STDBY', 'R24', 'R26'))):
        y = 50.8 + i * 20.32
        a, b = res(ref_s, '10k', (50.8, y))
        s.append(glabel(name, a, 180))
        node = (b[0] + 7.62, b[1])
        s.append(wire(b, node))
        s.append(glabel(name + '_IO', node, 0))
        # Pull-down vom GPIO-Knoten nach GND
        pa, pb = res(ref_p, '1M', (node[0] - 2.54, y + 6.35), rot=0)
        s.append(wire((pa[0], node[1]), pa))
        s.append(junction((pa[0], node[1])))
        gnd(pb)

    # --- WS2812B Unterleuchtung ---
    s.append(text('Unterleuchtung: 2x WS2812B-V6 an beiden Enden der Platine (optional bestueckbar)\n'
                  'LED_VCC = +3V3 ueber P-FET Q6 (LED_EN low = an). Datenblatt: VDD typ. ab 3,7 V,\n'
                  'an 3,3 V meist funktionsfaehig, aber dunkler. Pull-up R20 auf LED_DIN (Strapping IO2).',
                  (127, 22.86)))
    d6, d7 = (172.72, 63.5), (215.9, 63.5)
    for ref, at in (('D6', d6), ('D7', d7)):
        s.append(symbol(LED, ref, 'WS2812B-V6', at, footprint='waage:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm',
                        lcsc='C52917433', project=PROJECT, path=path, ref_off=(3.81, -8.89), val_off=(3.81, 8.89)))
        vdd = pin_end(LED, at, 1)
        s.append(glabel('LED_VCC', vdd, 90))
        if ref == 'D6':  # LED_VCC kommt vom P-FET Q6 (passiv) -> PWR_FLAG
            FLG = ensure_lib_symbol(s, lib_symbol('power:PWR_FLAG'))
            f = (vdd[0] - 7.62, vdd[1])
            s.append(wire(vdd, f))
            s.append(junction(vdd))
            s.append(symbol(FLG, '#FLG101', 'PWR_FLAG', f, project=PROJECT, path=path, ref_off=(0, -6.35), val_off=(0, -3.81)))
        gnd(pin_end(LED, at, 3))
    # Datenleitung: LED_DIN -> R27 -> D6 -> D7
    din6 = pin_end(LED, d6, 4)
    a, b = res('R27', '100', (din6[0] - 10.16, din6[1]))
    s.append(glabel('LED_DIN', a, 180))
    s.append(wire(b, din6))
    s.append(wire(pin_end(LED, d6, 2), pin_end(LED, d7, 4)))
    s.append(no_connect(pin_end(LED, d7, 2)))
    for ref, x in (('C17', 147.32), ('C18', 157.48)):
        at = (x, 88.9)
        s.append(symbol(C, ref, '100nF', at, footprint='waage:C_0603_1608Metric', lcsc='C1591',
                        project=PROJECT, path=path))
        s.append(glabel('LED_VCC', pin_end(C, at, 1), 90))
        gnd(pin_end(C, at, 2))
    s.append(text('C17 an D6, C18 an D7 platzieren', (139.7, 99.06)))

    # --- Testpunkt Debug-UART ---
    s.append(text('Debug-UART (TX). Flashen und Log laufen ueber USB.', (25.4, 106.68)))
    tp = (38.1, 119.38)
    s.append(symbol(TP, 'TP1', 'DBG_TX', tp, footprint='waage:TestPoint_Pad_D1.5mm', project=PROJECT, path=path,
                    in_bom=False, ref_off=(2.54, -2.54), val_off=(2.54, 0)))
    s.append(glabel('DBG_TX', pin_end(TP, tp, 1), 180))
    s.append([Sym('sheet_instances'), [Sym('path'), Str('/'), [Sym('page'), Str('1')]]])
    finish_sheet_file(s)
    return s


R_LCSC_ALL = R_LCSC

HX711_PIN_TYPES = {'VSUP': 'power_in', 'DVDD': 'power_in', 'AVDD': 'power_in', 'AGND': 'power_in',
                   'XI': 'input', 'XO': 'output', 'RATE': 'input', 'PD_SCK': 'input', 'DOUT': 'output'}


def fix_hx711(sub):
    """Eagle-Import aufräumen: VCC/VDD-Symbole sind +3V3, Pin-Typen des HX711 richtigstellen."""
    v33 = ensure_lib_symbol(sub, lib_symbol('power:+3V3'))
    for sym in findall(sub, 'symbol'):
        lid = find(sym, 'lib_id')
        if lid[1] in ('ESP32_und_Akku-eagle-import:VCC', 'ESP32_und_Akku-eagle-import:VDD'):
            lid[1] = Str('power:+3V3')
            prop(sym, 'Value')[2] = Str('+3V3')
    # AVDD (E+) kommt vom PNP Q4: PWR_FLAG direkt am Pin 3 von U5
    flg = ensure_lib_symbol(sub, lib_symbol('power:PWR_FLAG'))
    root = '/' + str(find(load(os.path.join(D, 'hauptplatine.kicad_sch')), 'uuid')[1])
    hx = [sh for sh in findall(load(os.path.join(D, 'hauptplatine.kicad_sch')), 'sheet')
          if prop(sh, 'Sheetname')[2] == 'HX711'][0]
    sub.append(symbol(flg, '#FLG201', 'PWR_FLAG', (160.02, 88.9), rot=90, project=PROJECT,
                      path=root + '/' + str(find(hx, 'uuid')[1]), ref_off=(-6.35, 0), val_off=(-3.81, -2.54)))
    for s in findall(find(sub, 'lib_symbols'), 'symbol'):
        if s[1] == 'ESP32_und_Akku-eagle-import:HX711HX711':
            for w in walk(s):
                if w and w[0] == 'pin' and str(find(w, 'name')[1]) in HX711_PIN_TYPES:
                    w[1] = Sym(HX711_PIN_TYPES[str(find(w, 'name')[1])])


def main():
    root_path = os.path.join(D, 'hauptplatine.kicad_sch')
    sch = load(root_path)
    root = str(find(sch, 'uuid')[1])
    if any(prop(sh, 'Sheetname')[2] == 'status' for sh in findall(sch, 'sheet')):
        sys.exit('schon umgebaut')
    update_parts(sch)
    sync_lib_symbols(sch)
    rebuild_front_header(sch, root)
    rename_io_labels(sch)
    swap_switch(sch)
    sheet_uuid = add_status_sheet(sch, root)
    save(root_path, sch)
    save(os.path.join(D, 'status.kicad_sch'), build_status(root, sheet_uuid))
    for f in ('hx711.kicad_sch', 'buzzer.kicad_sch'):
        sub = load(os.path.join(D, f))
        update_parts(sub)
        sync_lib_symbols(sub)
        if f == 'hx711.kicad_sch':
            fix_hx711(sub)
        save(os.path.join(D, f), sub)
    print('ok')


if __name__ == '__main__':
    main()
