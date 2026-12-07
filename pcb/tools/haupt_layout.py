"""Mechanik und Platzierung der Hauptplatine Rev. 2 (Variante V1: Platine als Boden, Wägezelle mittig darüber).

Koordinaten in mm, KiCad-Board-Koordinaten (y nach unten). Vorderkante y=100 trägt die Front-Platine (J1).
Die Wägezelle (75 x 12,7 x 12,7, M3-Gewinde) schraubt am festen Ende (links) durch die nach links offene U-Aussparung
direkt auf einen Dom des Gehäusebodens. Unter der Zelle sitzen keine Bauteile (Sperrfläche im Board).
Gewinde am festen Ende: Lochkanten 4 mm bzw. 14 mm (Annahme: Abstand der Löcher Kante-Kante) vom Zellenende.

Gehäuse (3D-Druck): Wanne aus einem Teil mit Deckel, Wand 4 mm, Platine wird schräg eingesetzt:
USB-C und Ein/Aus-Schalter liegen beide an der linken Kante. Der USB-Mund steht 1,25 mm über,
der Schalterkörper liegt bündig an der Kante (Hebel 6 mm -> 2 mm außen). Um die USB-Öffnung
außen eine Tasche, damit der Stecker voll einrastet (~1-1,2 mm Restwand).
"""
BOARD = (100.0, 100.0, 185.0, 160.0)          # x0, y0, x1, y1 (85 x 60), Ecken R1
CORNER = 1.0
CELL = (105.0, 123.65, 180.0, 136.35)         # Wägezelle mittig auf der Platine, festes Ende links
CELL_HOLES = [(110.5, 130.0), (127.5, 130.0)]  # M3, Mitte: 4+1,5 und 4+3+14+1,5 mm vom Ende
CUTOUT = (100.0, 122.5, 132.0, 137.5)         # U-Aussparung für den Dom, nach links offen (bis 3 mm hinter Loch 2)
CUTOUT_R = 1.5
TALL = set()                                  # unter der Zelle ist gar nichts erlaubt
OVER_EDGE = {'J5', 'SW1'}                     # ragen bewusst über die Kante (USB-Buchse, Schalterhebel)

# ref: (x, y, Drehung, Seite)
P = {
    # --- vorne links: USB, ESD, Laden, LED vorne ---
    'J5': (102.4, 106.8, 270, 'F'),     # Mund 1,25 mm über der Kante (vordere Schirmlaschen brauchen 0,5 mm Rand)
    'SW1': (102.2, 117.05, 270, 'F'),    # Schiebeschalter bündig an der linken Kante, Hebel nach außen
    'U7': (111.4, 108.0, 90, 'F'), 'R7': (111.4, 103.8, 0, 'F'), 'R15': (111.4, 112.2, 0, 'F'),
    'U2': (118.4, 104.0, 0, 'F'), 'R2': (115.8, 108.2, 0, 'F'), 'C12': (120.2, 108.2, 0, 'F'),
    'C20': (113.0, 102.0, 0, 'F'),   # 10 µF am TP4056-Eingang (Datenblatt)
    'R4': (124.4, 103.5, 0, 'F'), 'R3': (124.4, 106.9, 0, 'F'),   # Pull-ups CHRG/STDBY (Lade-LEDs entfallen)
    'Q5': (116.0, 112.0, 0, 'F'), 'D5': (120.6, 112.0, 0, 'F'), 'R18': (125.2, 112.0, 90, 'F'),
    # --- LDO ---
    'U1': (114.2, 118.2, 0, 'F'), 'C1': (118.6, 117.2, 0, 'F'), 'C2': (118.6, 119.2, 0, 'F'),
    'C14': (122.6, 117.4, 0, 'F'), 'FB1': (122.6, 120.0, 0, 'F'),
    # --- vorne Mitte: Front-Stecker, LED-Schalter ---
    'J1': (148.85, 112.5, 270, 'F'),    # liegende Buchse, Einführung 2,5 mm hinter der Vorderkante (Abstandshalter der Front-Stiftleiste liegt auf)
    'Q6': (128.6, 103.4, 0, 'F'),
    # LED-Schalter aus VSW (Review kicad-happy): NPN-Treiber Q7, Gate-Pull-up R29, Basis R30/R31
    'Q7': (132.6, 103.8, 90, 'F'), 'R29': (128.0, 107.4, 0, 'F'), 'R30': (132.6, 107.4, 180, 'F'),
    'R31': (132.6, 109.2, 0, 'F'),
    # --- vorne rechts: ESP32 (Antenne an der rechten Kante), Beschaltung, BOOT ---
    'U6': (176.5, 108.0, 270, 'F'),
    'C13': (166.8, 105.8, 90, 'F'),   # EN-Kondensator an der Modulecke (kurz zum EN-Pin)
    'R16': (156.2, 104.0, 90, 'F'),
    'R21': (159.8, 104.0, 90, 'F'), 'R22': (161.6, 104.0, 90, 'F'),
    # 3V3-Abblockung so nah am ESP-Pin 3 wie möglich (Espressif: 10 µF + 100 nF), Rest über die 3V3-Ebene In2
    'C15': (163.4, 104.0, 90, 'F'), 'C19': (167.0, 102.3, 90, 'F'),
    'R23': (154.8, 108.0, 0, 'F'), 'R25': (154.8, 109.8, 0, 'F'),
    'R24': (154.8, 111.6, 0, 'F'), 'R26': (154.8, 113.4, 0, 'F'),
    'R13': (159.0, 108.4, 90, 'F'), 'R14': (160.8, 108.4, 90, 'F'), 'C16': (162.6, 108.4, 90, 'F'),
    'TP1': (165.6, 112.6, 0, 'F'),
    'SW2': (159.0, 119.0, 0, 'F'),
    'H1': (174.0, 120.0, 0, 'F'),
    # --- LED vorne (Mitte rechts) ---
    'D6': (140.0, 117.6, 0, 'F'),
    'U8': (133.2, 117.6, 0, 'F'), 'C21': (133.2, 120.2, 180, 'F'), 'R19': (130.0, 117.6, 90, 'F'),  # Pegelwandler DIN, Strapping-Pull-up GPIO2
    'C17': (146.0, 116.0, 0, 'F'), 'R27': (146.0, 118.0, 0, 'F'),
    # --- hinten, über dem Akku: Wägezellen-Stecker und HX711 ---
    'H3': (104.0, 142.0, 0, 'F'),
    # HX711 nach Datenblatt-Layout (Avia Fig. 5): Analogseite (Pins 1-8) unten, alles dicht am Pin.
    #   unter U5: C6 (AVDD-100n an Pin 3/5), C11 (VBG an Pin 6/5); Pin 4 (VFB) per Via zum Teiler
    #   links: 3V3-Abblockung C7 (DVDD) / C5 (VSUP) / C10, Regler Q4 + C8 + Teiler R10/R11, RATE (R12/JP1)
    #   rechts: Eingangsfilter R9/R8 + C9 direkt an INA+/INA-, dahinter J6 (E- = GND-Ebene über das THT-Pad)
    'U5': (137.5, 140.2, 90, 'F'),
    'C6': (136.2, 145.2, 0, 'F'), 'C11': (139.2, 145.2, 0, 'F'),
    'C7': (130.6, 138.6, 180, 'F'), 'C5': (131.4, 141.4, 90, 'F'), 'C10': (127.3, 139.6, 0, 'F'),
    'Q4': (128.4, 143.6, 270, 'F'),
    'C8': (124.4, 142.9, 180, 'F'), 'R10': (124.4, 145.4, 0, 'F'), 'R11': (120.9, 145.4, 0, 'F'),
    'R12': (124.0, 139.4, 90, 'F'), 'JP1': (121.6, 139.6, 0, 'F'),
    'FB2': (121.2, 141.6, 0, 'F'),   # Ferrit +3V3 -> HX_VDD
    'C9': (144.0, 144.2, 90, 'F'), 'R9': (146.4, 143.4, 180, 'F'), 'R8': (146.4, 145.1, 180, 'F'),
    'J6': (150.8, 140.0, 270, 'F'),
    # --- hinten: Akku, Schutzschaltung beim -BATT-Pad, LED hinten, Schalter ---
    'BT1': (132.0, 153.0, 0, 'F'),
    'D7': (168.0, 140.6, 0, 'F'), 'C18': (168.0, 145.2, 0, 'F'),
    'U3': (167.0, 149.4, 0, 'F'), 'Q1': (167.0, 153.2, 0, 'F'), 'C3': (167.0, 156.6, 0, 'F'),
    'R6': (167.0, 158.4, 0, 'F'), 'R5': (171.0, 156.6, 0, 'F'), 'C4': (171.2, 158.6, 0, 'F'),
    'H2': (180.8, 156.4, 0, 'F'),
    # --- Buzzer hinten rechts ---
    'BZ1': (178.5, 142.6, 0, 'F'), 'Q2': (175.0, 150.4, 0, 'F'), 'R17': (179.4, 149.4, 0, 'F'),
    'D4': (180.6, 151.8, 0, 'F'), 'R28': (175.0, 153.4, 0, 'F'),   # Basis-Pull-down Q2
}
