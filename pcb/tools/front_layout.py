"""Mechanik und Platzierung der Front-Platine (85 x 17,5 mm, 2 Lagen).

KiCad-Koordinaten: Ursprung der Kontur bei (100, 100), F-Seite = Vorderseite (zum Benutzer), y nach unten.
x_front = 100 + (185 - x_haupt): von vorn gesehen ist die USB-Seite der Hauptplatine rechts.
Höhen im Gehäuse (z ab Innenboden): Hauptplatine 3,0-4,6 mm, Front-Platine 0,5-18,0 mm, also y = 100 + (18,0 - z).
Die gerade Stiftleiste J1 (Abstandshalter hinten, liegt auf der Hauptplatine auf) steckt in die liegende Buchse
J1 der Hauptplatine; Stiftmitte 1,27 mm über der Hauptplatine (z = 5,87 -> y = 112,13).
"""
BOARD = (100.0, 100.0, 185.0, 117.5)
CORNER = 1.0
PIN_Y = 112.13

# ref: (x, y, Drehung, Seite)
P = {
    'J1': (136.15, PIN_Y, 270, 'B'),     # Pin 1 gegenüber Haupt-J1 Pin 1 (x_haupt 148,85)
    'J2': (125.4, 103.19, 0, 'F'),       # OLED-Modul 38 x 12, Pins links (von vorn), mit Abstandshalter (J1 darunter)
    # Touch-Module quer (14 breit x 11 hoch, y 98,8-109,8 -> z 8,2-19,2, 1,2 über der Kante): hochkant reichten sie bis z 2,9 und
    # stießen in die Vorderkante der Hauptplatine (z 3,0-4,6). Stiftreihe außen, Sensorfläche innen.
    # Modul ist mit Chip ~2,7 mm dick (hinten): Unterkante z 8,2 über ESP32-Modul (z 7,0) und USB-C-Buchse (z 7,9).
    'J3': (103.5, 104.3, 270, 'B'),        # Touch links (von hinten gesehen), Modul x 102-116
    'J4': (181.5, 104.3, 90, 'B'),         # Touch rechts, Modul x 169-183
    'H1': (120.0, 108.75, 0, 'F'),
    'H2': (165.0, 108.75, 0, 'F'),
}
