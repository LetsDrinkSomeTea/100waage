"""Mechanik und Platzierung der Hauptplatine Rev. 2 (Variante V1: Platine als Boden, Wägezelle mittig darüber).

Koordinaten in mm, KiCad-Board-Koordinaten (y nach unten). Vorderkante y=100 trägt die Front-Platine (J1).
Die Wägezelle schraubt am festen Ende (links) durch die Aussparung direkt auf einen Dom des Gehäusebodens.
Unter der Zelle sind nur flache Bauteile erlaubt (Abstand Platine-Zelle ~3 mm über den Dom).
"""
BOARD = (100.0, 100.0, 180.0, 144.0)          # x0, y0, x1, y1, Ecken R1
CORNER = 1.0
CELL = (102.5, 114.65, 177.5, 127.35)         # Wägezelle 75 x 12,7, mittig im Gehäuse 86 x 54
CUTOUT = (103.0, 114.0, 127.0, 128.0)         # Aussparung für den Dom am festen Ende
CUTOUT_R = 1.5
FLAT_MAX = 2.0                                # max. Bauteilhöhe unter der Zelle (mm)
TALL = {'J5', 'BZ1', 'J1', 'J6', 'SW1', 'U6', 'BT1'}   # höher als FLAT_MAX: nicht unter der Zelle

# ref: (x, y, Drehung, Seite)
P = {
    # --- Vorderstreifen links: USB, ESD, Laden ---
    'J5': (103.6, 107.4, 270, 'F'),
    'U7': (111.2, 107.4, 90, 'F'), 'R7': (111.2, 103.2, 0, 'F'), 'R15': (111.2, 111.6, 0, 'F'),
    'U2': (117.8, 103.8, 0, 'F'), 'R2': (115.2, 107.6, 0, 'F'), 'C12': (119.4, 107.6, 0, 'F'),
    'D2': (123.4, 101.6, 0, 'F'), 'R4': (123.4, 103.3, 0, 'F'),
    'D3': (123.4, 105.0, 0, 'F'), 'R3': (123.4, 106.7, 0, 'F'),
    # --- Power-Path ---
    'Q5': (115.8, 111.6, 0, 'F'), 'D5': (120.2, 111.6, 0, 'F'), 'R18': (124.2, 112.8, 0, 'F'),
    # --- Buzzer ---
    'BZ1': (131.0, 105.3, 0, 'F'), 'Q2': (129.6, 112.4, 0, 'F'), 'R17': (126.6, 112.0, 90, 'F'),
    'D4': (134.4, 112.6, 0, 'F'),
    # --- Front-Stecker, Wägezellen-Stecker, LED-Schalter, LED vorne ---
    'J1': (152.6, 101.9, 270, 'F'),
    'J6': (138.2, 108.6, 0, 'F'),
    'Q6': (153.0, 106.0, 0, 'F'), 'R19': (152.6, 109.6, 0, 'F'),
    'D6': (158.6, 108.4, 0, 'F'), 'C17': (158.6, 112.4, 0, 'F'), 'R27': (153.2, 112.0, 0, 'F'),
    'H1': (148.0, 110.6, 0, 'F'),
    # --- ESP32 vorne rechts, Antenne an der rechten Kante ---
    'U6': (171.5, 107.4, 270, 'F'),
    # --- unter der Zelle (flach): LDO ---
    'U1': (131.4, 117.4, 0, 'F'), 'C1': (130.6, 120.4, 0, 'F'), 'C2': (134.0, 120.4, 0, 'F'),
    'C14': (132.0, 122.6, 0, 'F'), 'FB1': (132.0, 125.0, 0, 'F'),
    # --- unter der Zelle: HX711 ---
    'U5': (145.2, 121.2, 90, 'F'),
    'Q4': (138.0, 117.0, 0, 'F'), 'R10': (138.0, 119.8, 0, 'F'), 'R11': (138.0, 121.6, 0, 'F'),
    'C6': (138.0, 123.4, 0, 'F'), 'C8': (138.2, 125.6, 0, 'F'),
    'C5': (142.0, 116.2, 0, 'F'), 'C10': (145.4, 116.2, 0, 'F'), 'C7': (148.8, 116.2, 0, 'F'),
    'C11': (152.0, 116.2, 0, 'F'),
    'R8': (141.6, 126.4, 0, 'F'), 'R9': (144.8, 126.4, 0, 'F'), 'C9': (148.0, 126.4, 0, 'F'),
    'R12': (152.2, 119.0, 90, 'F'), 'JP1': (152.4, 123.4, 90, 'F'),
    # --- unter der Zelle: ESP-Beschaltung, Ladeerkennung, Akku-Spannung ---
    'R13': (154.6, 118.0, 90, 'F'), 'R14': (156.4, 118.0, 90, 'F'), 'C16': (158.4, 118.0, 90, 'F'),
    'C13': (160.2, 118.0, 90, 'F'), 'C15': (162.0, 118.0, 90, 'F'),
    'SW2': (157.6, 123.6, 0, 'F'),
    'R20': (163.8, 116.6, 90, 'F'), 'R21': (165.6, 116.6, 90, 'F'), 'R22': (167.4, 116.6, 90, 'F'),
    'R16': (171.2, 118.6, 0, 'F'),
    'R23': (175.6, 116.4, 0, 'F'), 'R25': (175.6, 118.2, 0, 'F'),
    'R24': (175.6, 120.0, 0, 'F'), 'R26': (175.6, 121.8, 0, 'F'),
    'C18': (171.0, 121.6, 0, 'F'), 'TP1': (171.0, 124.6, 0, 'F'),
    'H2': (165.4, 123.4, 0, 'F'),   # Schraubenkopf liegt unter der Zelle: Platine vor der Zelle montieren
    # --- hinten: Akku, Schutzschaltung rechts beim -BATT-Pad, Schalter, LED hinten ---
    'BT1': (132.6, 136.0, 0, 'F'),
    'U3': (166.6, 130.4, 0, 'F'), 'Q1': (166.6, 134.2, 0, 'F'), 'C3': (166.6, 137.6, 0, 'F'),
    'R6': (166.6, 139.4, 0, 'F'), 'R5': (166.6, 141.2, 0, 'F'), 'C4': (161.0, 128.4, 0, 'F'),
    'D7': (175.6, 130.4, 0, 'F'), 'SW1': (174.0, 137.4, 0, 'F'),
}
