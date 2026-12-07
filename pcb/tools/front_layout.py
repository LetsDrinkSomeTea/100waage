"""Mechanik und Platzierung der Front-Platine (85 x 17,5 mm, 2 Lagen).

KiCad-Koordinaten: Ursprung der Kontur bei (100, 100), F-Seite = Vorderseite (zum Benutzer), y nach unten.
x_front = 100 + (185 - x_haupt): von vorn gesehen ist die USB-Seite der Hauptplatine rechts.
Kupfer-Sperrfläche x 100-112 (vor der ESP-Antenne der Hauptplatine).
Höhen im Gehäuse (z ab Innenboden): Hauptplatine 3,0-4,6 mm, Front-Platine 0,5-18,0 mm, also y = 100 + (18,0 - z).
Die gerade Stiftleiste J1 (Abstandshalter hinten, liegt auf der Hauptplatine auf) steckt in die liegende Buchse
J1 der Hauptplatine; Stiftmitte 1,27 mm über der Hauptplatine (z = 5,87 -> y = 112,13).
"""
BOARD = (100.0, 100.0, 185.0, 117.5)
CORNER = 1.0
ANTENNA_KEEPOUT = (100.0, 100.0, 112.0, 117.5)
PIN_Y = 112.13

# ref: (x, y, Drehung, Seite)
P = {
    'J1': (136.15, PIN_Y, 270, 'B'),     # Pin 1 gegenüber Haupt-J1 Pin 1 (x_haupt 148,85)
    'J2': (130.4, 103.19, 0, 'F'),       # OLED-Modul 38 x 12 (x 128,5-166,5 -> X 18,5-56,5), Pins links (von vorn)
    # Touch-Module VORN (Sensor nach außen, Bauteilseite zur Platine, Stiftleiste mit 2,5-mm-Abstandshalter), hochkant
    # 11 breit x 14 hoch, Stiftreihe oben (y 101,5 -> z 16,5), Modul z 4,0-18,0; stecken in Taschen der Vorderwand.
    # J3 mit Abstand zur ESP-Antenne (X 78,9-85 = x 100-106): Modul X 57,5-68,5, also > 10 mm daneben.
    'J3': (122.0, 101.5, 0, 'F'),        # Touch links (von hinten gesehen) = von vorn rechts, X 63
    'J4': (178.0, 101.5, 0, 'F'),        # Touch rechts (von hinten) = von vorn links, X 7 (symmetrisch zum OLED-Fenster X 35)
}
