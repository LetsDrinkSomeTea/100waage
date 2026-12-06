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
    'J3': (111.0, 102.6, 180, 'B'),        # Touch links (von vorn), flach ohne Abstandshalter
    'J4': (174.0, 102.6, 180, 'B'),        # Touch rechts
    'H1': (120.0, 108.75, 0, 'F'),
    'H2': (165.0, 108.75, 0, 'F'),
}
