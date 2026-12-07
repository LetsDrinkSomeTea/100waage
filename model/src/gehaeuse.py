"""Gehäuse 100waage Rev. 2 für den 3D-Druck (PLA, Bambu P2S): Wanne, Seitenblende, Wägeschale.

Koordinaten wie die Platinen-STEPs (Ursprung = linke vordere Ecke der Hauptplatine, KiCad (100, 100)):
X = x_kicad - 100 (nach rechts), Y = 100 - y_kicad (Vorderkante der Hauptplatine bei Y = 0, Rückseite bei -60),
Z ab Innenboden der Wanne (Hauptplatine 3,0-4,6, Front-Platine 0,5-18,0; aus pcb/tools/*_layout.py).
Der Benutzer steht bei +Y vor dem Display.

Aufbau
- Wanne: Boden mit drei Schraubdomen für die Hauptplatine, Stützstiften und dem Sockel für das feste Ende der
  Wägezelle (durch die U-Aussparung der Platine, M4 von unten). Vorderwand mit Kanal für das OLED-Modul
  (von oben eingeschoben), Sichtfenster und zwei Taschen für die Touchmodule (von oben offen, davor 1,4 mm PLA).
  Links eine niedrige Brüstung bis unter USB-C und Schalter.
- Seitenblende: steckt von oben in Nuten der Vorder-/Rückwand und schließt die linke Seite; USB-C-Öffnung mit
  Steckertasche, Schlitz für den Schiebeschalter. Erst nach den Platinen einsetzen.
- Wägeschale: liegt als Deckel mit umlaufender Schürze über der Wanne, nur am freien Ende der Wägezelle
  verschraubt (M4 von oben). 0,5 mm Luft über den Wänden = Überlastanschlag.
  Oberseite mit Einleger (zweite Farbe, nur die obersten 0,6 mm) und Lichtfenstern über den LEDs D6/D7.

Platinen werden senkrecht eingesetzt (Front-Platine vorher auf J1 gesteckt).
Check: cad model dfm "$ID" --process printing --technology fdm
"""
import build123d as bd
from cad import model, xbf

# --- Platinen und Bauteile (aus den Layout-Skripten) ---
BOARD_Z = 3.0              # Unterseite Hauptplatine über dem Innenboden
PCB_T = 1.6
FRONT_T = 1.6              # Front-Platine, Y 0 .. 1,6
FRONT_Z = (0.5, 18.0)
CELL = (5.0, 80.0, -36.35, -23.65)       # Wägezelle 75 x 12,7 (X0, X1, Y0, Y1), festes Ende links
CELL_H = 12.7
CELL_GAP = 1.5             # Luft Zelle - Platinenoberseite
CELL_Z0 = BOARD_Z + PCB_T + CELL_GAP     # 6,1
CELL_Z1 = CELL_Z0 + CELL_H               # 18,8
CUTOUT = (0.0, 32.0, -37.5, -22.5)       # U-Aussparung der Platine
HOLES_M25 = [(74.0, -20.0), (80.8, -56.4), (4.0, -42.0)]   # H1 H2 H3
OLED_PCB = (18.5, 56.5, 5.0, 17.0)       # X0 X1 Z0 Z1 (Modul 38 x 12, liegt flach vorn auf der Front-Platine)
OLED_GLASS = (20.0, 50.0, 5.6, 16.4)
OLED_PCB_T, OLED_GLASS_T = 1.2, 1.5
# TTP223-Module vorn auf der Front-Platine (Sensor nach außen), auf Stiftleiste mit 2,5-mm-Kunststoff-Abstandshalter,
# hochkant 11 x 14, Stiftreihe oben (Z 16,5). J3 X 57,5-68,5 (> 10 mm neben der ESP-Antenne X 78,9), J4 symmetrisch zum Fenster.
TOUCH = [(63.0, 11.0), (7.0, 11.0)]      # Modulmitte (X, Z) J3 / J4 (von vorn gesehen umgekehrt)
TOUCH_W, TOUCH_Z = 11.0, (4.0, 18.0)
TOUCH_SPACER, TOUCH_PCB_MAX = 2.5, 1.6  # Abstandshalter der Stiftleiste, Modul-Leiterplatte bis 1,6 mm
TOUCH_PIN_Z = 16.5
USB = (-11.27, -2.33, 4.65, 7.91)        # Y0 Y1 Z0 Z1 des Steckergehäuses (Mund bei X = -1,28)
SWITCH = (-17.05, 7.45)                  # Hebel Y, Z (Mitte des Hebelwegs, aus dem 3D-Modell)
LEDS = [(40.0, -17.6), (64.0, -42.0)]    # Lichtfenster über D6, D7 (D7: Fenster 4 mm versetzt, neben dem Schalenbock)

# --- Gehäuse ---
WALL = 3.0
FRONT_WALL = 5.6           # Touch-Taschen: Modul bis Y 6,0, davor 1,4 mm PLA
SIDE_WALL = 3.0            # Seitenblende
FLOOR = 2.0
GAP = 0.2                  # Luft Platine - Wand
IN_X = (-0.2, 85.0 + 0.3)  # links: Schalterkörper liegt an der Blende an
IN_Y = (-60.0 - 0.3, FRONT_T + GAP)
OVERLOAD = 0.5             # Überlastweg: Schale setzt nach 0,5 mm auf der Wanne auf (Zelle 3 kg biegt sich bei Nennlast ~0,2-0,3 mm)
TUB_TOP = CELL_Z1 + 2.0 - OVERLOAD      # 20,3: Schalenunterseite 20,8
SILL_TOP = 4.35            # Brüstung links bis unter USB/Schalter
R_OUT = 3.0
OUT_X = (IN_X[0] - SIDE_WALL, IN_X[1] + WALL)
OUT_Y = (IN_Y[0] - WALL, IN_Y[1] + FRONT_WALL)

PAN_GAP = 0.8
PAN_SKIRT_T = 2.0
PAN_SKIRT_H = 3.0
PAN_T = 3.0
PAN_Z0 = CELL_Z1 + 2.0                   # 20,8
INLAY_T = 0.6
CAP_DEPTH = 3.4           # Senkung in der Schale: Kopf 2,2 + Kappe 1,2
CAP_T = 1.2

M4_SLOTS = [(4.5, 7.5), (17.5, 21.0)]    # Lochmitten ab Zellenende (Zellen: 4x M4 oder M4/M5, Charge prüfen)

COL_TUB = "#1d1d1d"        # PLA Matte Kohlschwarz
COL_PAN = "#fec600"        # PLA Basic Sonnenblumen-Gelb
COL_INLAY = "#f4f1ea"      # PLA Matte Elfenbeinweiß


def rbox(x0, x1, y0, y1, z0, z1, r):
    """Quader mit senkrecht gerundeten Kanten."""
    sk = bd.RectangleRounded(x1 - x0, y1 - y0, r) if r > 0 else bd.Rectangle(x1 - x0, y1 - y0)
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.extrude(sk, z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def slot_z(xa, xb, y, d, z0, z1):
    """Senkrechtes Langloch (Achse X) von xa bis xb (Mitten), Breite d."""
    sk = bd.SlotCenterToCenter(xb - xa, d) if xb > xa else bd.Circle(d / 2)
    return bd.Pos((xa + xb) / 2, y, z0) * bd.extrude(sk, z1 - z0)


def cell_slots(fixed_end, d, z0, z1):
    yc = (CELL[2] + CELL[3]) / 2
    out = []
    for a, b in M4_SLOTS:
        xa, xb = (CELL[0] + a, CELL[0] + b) if fixed_end else (CELL[1] - b, CELL[1] - a)
        out.append(slot_z(xa, xb, yc, d, z0, z1))
    return out


GROOVE = (-1.9, -0.5)      # Nut für die Blende in Vorder- und Rückwand (X-Bereich), 1,0 tief
GROOVE_D = 1.0


def wanne_body():
    x0, x1 = OUT_X; y0, y1 = OUT_Y
    shell = rbox(x0, x1, y0, y1, -FLOOR, TUB_TOP, R_OUT)
    cav = box(IN_X[0], IN_X[1], IN_Y[0], IN_Y[1], 0, TUB_TOP + 1)
    # links offen bis auf die Brüstung (die Blende schließt den Rest)
    left = box(x0 - 1, IN_X[0] + 0.01, IN_Y[0], IN_Y[1], SILL_TOP, TUB_TOP + 1)
    body = shell - cav - left
    # Nuten für die Blende
    for yy in (IN_Y[0] - GROOVE_D, IN_Y[1]):
        body -= box(GROOVE[0], GROOVE[1], yy, yy + GROOVE_D, SILL_TOP, TUB_TOP + 1)
    # Schraubdome für die Hauptplatine (M2,5 x 5 selbstschneidend, Kernloch 2,2, 4 mm tief)
    for x, y in HOLES_M25:
        body += bd.Pos(x, y, 0) * bd.Cylinder(2.9, BOARD_Z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        body -= bd.Pos(x, y, -0.8) * bd.Cylinder(1.1, BOARD_Z + 0.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Stützstifte unter Akkuhalter und vorn
    for x, y in ((25.0, -53.0), (50.0, -53.0), (60.0, -6.0)):
        body += bd.Pos(x, y, 0) * bd.Cylinder(2.0, BOARD_Z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Sockel für das feste Ende der Wägezelle, durch die Platinenaussparung (1,15 mm Luft rundum)
    body += box(CELL[0] - 0.5, CELL[0] + 26.0, CELL[2], CELL[3], 0, CELL_Z0)
    for s in cell_slots(True, 4.4, -FLOOR - 1, CELL_Z0 + 1):
        body -= s
    for s in cell_slots(True, 7.9, -FLOOR - 1, 0.5):      # Senkung für Linsenkopf M4 (ISO 7380) von unten
        body -= s
    # Vorderwand: OLED-Kanal (von oben offen), Glastasche, Sichtfenster mit Fase
    fy = IN_Y[1]
    body -= box(OLED_PCB[0] - 0.5, OLED_PCB[1] + 0.5, fy - 0.1, fy + OLED_PCB_T + 0.3, OLED_PCB[2] - 0.5, TUB_TOP + 1)
    gy = fy + OLED_PCB_T + 0.3
    body -= box(OLED_GLASS[0] - 0.4, OLED_GLASS[1] + 0.4, gy - 0.1, gy + OLED_GLASS_T + 0.2, OLED_GLASS[2] - 0.4, OLED_GLASS[3] + 0.4)
    wy0 = gy + OLED_GLASS_T + 0.2
    cx = (OLED_GLASS[0] + OLED_GLASS[1]) / 2; cz = (OLED_GLASS[2] + OLED_GLASS[3]) / 2
    win_w, win_h = 26.0, 8.0
    skin = OUT_Y[1] - wy0
    win = bd.loft([bd.Plane.XZ.offset(-(wy0 - 0.01)) * bd.Pos(cx, cz) * bd.Rectangle(win_w, win_h),
                   bd.Plane.XZ.offset(-(OUT_Y[1] + 0.01)) * bd.Pos(cx, cz) * bd.Rectangle(win_w + 2 * skin, win_h + 2 * skin)])
    body -= win
    # Touch-Taschen (von oben offen wie der OLED-Kanal): Abstandshalter + Modul, davor 1,4 mm PLA
    ty = FRONT_T + TOUCH_SPACER + TOUCH_PCB_MAX + 0.3          # 6,0
    for x, z in TOUCH:
        xa, xb = x - TOUCH_W / 2 - 0.4, x + TOUCH_W / 2 + 0.4
        # an den OLED-Kanal anschließen statt einen Steg von 0,1 mm stehen zu lassen
        if 0 <= xa - (OLED_PCB[1] + 0.5) < 1.5: xa = OLED_PCB[1] + 0.4
        if 0 <= (OLED_PCB[0] - 0.5) - xb < 1.5: xb = OLED_PCB[0] - 0.4
        body -= box(xa, xb, fy - 0.1, ty, TOUCH_Z[0] - 0.4, TUB_TOP + 1)
        # Lötstellen der Stiftleiste vorn auf dem Modul (Stifte bündig kürzen)
        body -= box(x - 4.0, x + 4.0, ty - 0.1, ty + 0.6, TOUCH_PIN_Z - 1.5, TUB_TOP + 1)
        # flache Markierung außen (0,4 tief), mittig vor der Sensorfläche
        mark = bd.Plane.XZ.offset(-(OUT_Y[1] - 0.4)) * bd.Pos(x, z - 1.0) * bd.extrude(bd.Circle(5.0), -1.0)
        body -= mark
    # USB-C-Steckertasche und Schalter-Mulde reichen in die Brüstung
    body -= usb_pocket()
    body -= switch_recess()
    # Gummifüße (8 mm) und Beschriftung unten
    for x in (OUT_X[0] + 8, OUT_X[1] - 8):
        for y in (OUT_Y[0] + 8, OUT_Y[1] - 8):
            body -= bd.Pos(x, y, -FLOOR - 0.01) * bd.Cylinder(4.5, 0.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return body


def usb_pocket():
    y0, y1, z0, z1 = USB
    yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
    xo = OUT_X[0]
    # Öffnung für das Steckergehäuse (0,3 Luft) und Tasche 12,5 x 7 für den Steckerkörper, Restwand 1,0
    hole = bd.Plane.YZ.offset(xo - 1) * bd.Pos(yc, zc) * bd.extrude(bd.RectangleRounded(y1 - y0 + 0.6, z1 - z0 + 0.6, 1.0), SIDE_WALL + 2)
    pocket = bd.Plane.YZ.offset(xo - 1) * bd.Pos(yc, zc) * bd.extrude(bd.RectangleRounded(12.5, 7.0, 2.5), 1 + SIDE_WALL - 1.0)
    return hole + pocket


def switch_recess():
    y, z = SWITCH
    xo = OUT_X[0]
    slot = bd.Plane.YZ.offset(xo - 1) * bd.Pos(y, z) * bd.extrude(bd.RectangleRounded(4.8, 2.6, 0.6), SIDE_WALL + 2)
    rec = bd.Plane.YZ.offset(xo - 1) * bd.Pos(y, z) * bd.extrude(bd.RectangleRounded(12.0, 7.0, 2.0), 2.0)
    return slot + rec


def blende_body():
    c = 0.15                    # Spiel in den Nuten
    x0, x1 = OUT_X[0] + 0.0, IN_X[0] - 0.0
    y0, y1 = IN_Y[0] + c, IN_Y[1] - c
    b = box(x0 + c, x1 - c, y0, y1, SILL_TOP + c, TUB_TOP)
    for yy, sgn in ((IN_Y[0], -1), (IN_Y[1], 1)):
        ya, yb = (yy - GROOVE_D + c, yy + 0.01) if sgn < 0 else (yy - 0.01, yy + GROOVE_D - c)
        b += box(GROOVE[0] + c, GROOVE[1] - c, ya, yb, SILL_TOP + c, TUB_TOP)
    b -= usb_pocket()
    b -= switch_recess()
    return b


def schale_parts():
    """Wägeschale in zwei Körpern: Grundkörper und Einleger (oberste 0,6 mm)."""
    gx = PAN_GAP + PAN_SKIRT_T
    x0, x1 = OUT_X[0] - gx, OUT_X[1] + gx
    y0, y1 = OUT_Y[0] - gx, OUT_Y[1] + gx
    top = PAN_Z0 + PAN_T
    pan = rbox(x0, x1, y0, y1, PAN_Z0 - PAN_SKIRT_H, top, R_OUT + gx)
    pan -= rbox(OUT_X[0] - PAN_GAP, OUT_X[1] + PAN_GAP, OUT_Y[0] - PAN_GAP, OUT_Y[1] + PAN_GAP,
                PAN_Z0 - PAN_SKIRT_H - 1, PAN_Z0, R_OUT + PAN_GAP)
    pan = pan.fillet(1.2, pan.edges().group_by(bd.Axis.Z)[-1])
    # Bock am freien Ende der Zelle
    pan += box(CELL[1] - 25.5, CELL[1] + 1.5, CELL[2], CELL[3], CELL_Z1, PAN_Z0 + 0.01)
    pan += box(CELL[1] - 27.0, CELL[1] - 25.4, CELL[2], CELL[3], CELL_Z1 + 0.6, PAN_Z0 + 0.01)   # liegt nicht auf (Biegebereich)
    for s in cell_slots(False, 4.4, CELL_Z1 - 1, top + 1):
        pan -= s
    for s in cell_slots(False, 8.2, top - CAP_DEPTH, top + 1):   # Linsenkopf M4 x 6 + Abdeckkappe
        pan -= s
    # Einleger: umlaufende Linie 3 mm innen, "100" vorne (für den Benutzer bei +Y lesbar), Lichtfenster über D6/D7
    cxp = (x0 + x1) / 2
    r0 = R_OUT + gx
    fr = bd.RectangleRounded(x1 - x0 - 6.0, y1 - y0 - 6.0, r0 - 3.0) - bd.RectangleRounded(x1 - x0 - 9.2, y1 - y0 - 9.2, r0 - 4.6)
    inlay = bd.Pos(cxp, (y0 + y1) / 2, top - INLAY_T) * bd.extrude(fr, INLAY_T)
    for i, ch in enumerate("100"):          # Ziffern einzeln gesetzt: Abstand >= 0,8 mm zwischen den Glyphen
        x = cxp - (i - 1) * 7.2              # gedreht: erste Ziffer liegt bei +X (für den Benutzer links)
        inlay += bd.Pos(x, y1 - 10.6, top - INLAY_T) * bd.extrude(bd.Text(ch, 9.0, font_style=bd.FontStyle.BOLD, rotation=180), INLAY_T)
    for x, y in LEDS:
        inlay += bd.Pos(x, y, top - INLAY_T) * bd.Cylinder(4.5, INLAY_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        pan -= bd.Pos(x, y, PAN_Z0 - 0.5) * bd.Cylinder(4.0, PAN_T + 0.5 - INLAY_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    pan -= inlay
    return pan, inlay


@model
def wanne():
    w = wanne_body()
    w.label = "wanne"; w.color = COL_TUB
    return w


@model
def blende():
    b = blende_body()
    b.label = "blende"; b.color = COL_TUB
    return b


@model
def schale():
    pan, inlay = schale_parts()
    pan.label = "schale"; pan.color = COL_PAN
    inlay.label = "einleger"; inlay.color = COL_INLAY
    return bd.Compound(children=[pan, inlay], label="schale")


def kappen_body():
    """Abdeckkappen für die Schraubensenkungen der Schale (0,075 Spiel je Seite, bei Bedarf einkleben), Sichtseite unten liegend gedruckt."""
    out = []
    for i, (a, b) in enumerate(M4_SLOTS):
        k = slot_z(0, b - a, 0, 8.2 - 0.15, 0, CAP_T) if b > a else None
        k = bd.Pos(0, i * 12.0, 0) * k
        out.append(k)
    return out[0] + out[1]


@model
def schale_druck():
    """Schale wie gedruckt: Oberseite auf dem Bett (Einleger in den ersten 3 Lagen, Schürze nach oben)."""
    pan, inlay = schale_parts()
    top = PAN_Z0 + PAN_T
    flip = bd.Location((0, 0, top), (180, 0, 0))
    pan, inlay = flip * pan, flip * inlay
    pan.label = "schale"; pan.color = COL_PAN
    inlay.label = "einleger"; inlay.color = COL_INLAY
    return bd.Compound(children=[pan, inlay], label="schale_druck")


@model
def blende_druck():
    """Seitenblende wie gedruckt: Außenseite auf dem Bett."""
    b = bd.Rot(0, -90, 0) * blende_body()
    b.label = "blende"; b.color = COL_TUB
    return b


@model
def kappen():
    k = bd.Location((0, 0, CAP_T), (180, 0, 0)) * kappen_body()   # Sichtseite aufs Bett
    k.label = "kappen"; k.color = COL_PAN
    return k


def stand_ins():
    """Was die Platinen-STEPs nicht enthalten: Wägezelle, OLED, Touch-Module."""
    cell = box(CELL[0], CELL[1], CELL[2], CELL[3], CELL_Z0, CELL_Z1)
    cell.label = "waegezelle"; cell.color = "#b8bcc2"
    fy = FRONT_T
    oled = box(OLED_PCB[0], OLED_PCB[1], fy, fy + OLED_PCB_T, OLED_PCB[2], OLED_PCB[3]) + \
        box(OLED_GLASS[0], OLED_GLASS[1], fy + OLED_PCB_T, fy + OLED_PCB_T + OLED_GLASS_T, OLED_GLASS[2], OLED_GLASS[3])
    oled.label = "oled"; oled.color = "#2b4a7a"
    touch = []
    for i, (x, z) in enumerate(TOUCH):
        y0 = FRONT_T + TOUCH_SPACER
        t = box(x - TOUCH_W / 2, x + TOUCH_W / 2, y0, y0 + 1.0, TOUCH_Z[0], TOUCH_Z[1])          # Modul (1,0 mm)
        t += box(x - 3.8, x + 3.8, FRONT_T, y0, TOUCH_PIN_Z - 1.25, TOUCH_PIN_Z + 1.25)          # Abstandshalter
        t += box(x - 1.5, x + 1.5, y0 - 1.2, y0, 8.0, 11.0)                                       # Chip
        t.label = f"ttp223_{i + 1}"; t.color = "#c03030"
        touch.append(t)
    return [cell, oled] + touch


@model
def baugruppe():
    haupt, front = platinen()
    pan = schale().shape
    caps = []
    top = PAN_Z0 + PAN_T
    yc = (CELL[2] + CELL[3]) / 2
    for a, b in M4_SLOTS:
        c = bd.Pos(CELL[1] - b, yc, top - CAP_T) * slot_z(0, b - a, 0, 8.2, 0, CAP_T)
        c.label = f"kappe_{int(a)}"; c.color = COL_PAN
        caps.append(c)
    parts = [wanne().shape, blende().shape, pan, haupt, front] + caps + stand_ins()
    return bd.Compound(children=parts, label="100waage")


COL_SCREW = "#9aa0a6"


def schraube(x, y, z, d, l, kopf_d, kopf_h, kopf_unten, label):
    """Linsenkopfschraube; z = Auflage des Kopfes, Schaft nach oben (kopf_unten) oder nach unten."""
    head = bd.Cylinder(kopf_d / 2, kopf_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    head = head.fillet(min(kopf_h * 0.8, kopf_d / 2 - 0.1), head.edges().group_by(bd.Axis.Z)[-1])
    shaft = bd.Cylinder(d / 2, l, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    if kopf_unten:      # Kopf unten, Schaft zeigt nach oben
        s = bd.Pos(x, y, z) * (bd.Rot(180, 0, 0) * head + shaft)
    else:
        s = bd.Pos(x, y, z) * (head + bd.Pos(0, 0, -l) * shaft)
    s.label = label; s.color = COL_SCREW
    return s


def platinen():
    haupt = bd.Pos(0, 0, BOARD_Z) * xbf.read("platinen/hauptplatine.xbf")
    haupt.label = "hauptplatine"
    front = xbf.read("platinen/frontplatine.xbf")
    # Front-Platine: X = 85 - Xs, Y = Zs, Z = 18 + Ys
    loc = bd.Location(bd.Plane(origin=(85.0, 0.0, 18.0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)))
    front = loc * front
    front.label = "frontplatine"
    return haupt, front


# Explosionsabstände (Z) in Einbaureihenfolge
EX_FUESSE, EX_M4_UNTEN = -14.0, -30.0
EX_PLATINEN, EX_ZELLE, EX_BLENDE, EX_SCHALE = 32.0, 72.0, 36.0, 100.0


@model
def explosion():
    """Explosionsdarstellung: jedes Teil über/unter seinem Einbauort, Platinen als Ganzes."""
    parts = []
    # unten: Gummifüße, M4x10 von unten in das feste Ende der Zelle
    for x in (OUT_X[0] + 8, OUT_X[1] - 8):
        for y in (OUT_Y[0] + 8, OUT_Y[1] - 8):
            f = bd.Pos(x, y, -FLOOR + EX_FUESSE) * bd.Cylinder(4.0, 2.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
            f.label = f"fuss_{len(parts)}"; f.color = "#3a3a3a"
            parts.append(f)
    yc = (CELL[2] + CELL[3]) / 2
    for a, b in M4_SLOTS:
        parts.append(schraube(CELL[0] + (a + b) / 2, yc, -FLOOR + EX_M4_UNTEN, 4.0, 10.0, 7.6, 2.2, True,
                              f"m4x10_{int(a)}"))
    parts.append(wanne().shape)
    # Platinen (Front-Platine auf J1 gesteckt, mit OLED und Touchmodulen)
    haupt, front = platinen()
    cell, oled, *touch = stand_ins()
    for p in [haupt, front, oled] + touch:
        parts.append(bd.Pos(0, 0, EX_PLATINEN) * p)
    top = BOARD_Z + PCB_T + EX_PLATINEN
    for i, (x, y) in enumerate(HOLES_M25):
        parts.append(schraube(x, y, top + 14.0, 2.5, 5.0, 4.5, 1.8, False, f"m25x5_{i + 1}"))
    akku = bd.Pos(32.0, -53.0, top + 24.0) * bd.Rot(0, 90, 0) * bd.Cylinder(5.0, 44.0)
    akku.label = "akku_10440"; akku.color = "#2f6db3"
    parts.append(akku)
    # Wägezelle über dem Sockel, Seitenblende links darüber (von oben in die Nuten)
    parts.append(bd.Pos(0, 0, EX_ZELLE) * cell)
    parts.append(bd.Pos(-28.0, 0, EX_BLENDE) * blende().shape)
    # Schale, M4x6 von oben, Kappen
    parts.append(bd.Pos(0, 0, EX_SCHALE) * schale().shape)
    ptop = PAN_Z0 + PAN_T + EX_SCHALE
    for a, b in M4_SLOTS:
        x = CELL[1] - (a + b) / 2
        parts.append(schraube(x, yc, ptop + 10.0, 4.0, 6.0, 7.6, 2.2, False, f"m4x6_{int(a)}"))
        c = bd.Pos(CELL[1] - b, yc, ptop + 18.0) * slot_z(0, b - a, 0, 8.2, 0, CAP_T)
        c.label = f"kappe_{int(a)}"; c.color = COL_PAN
        parts.append(c)
    return bd.Compound(children=parts, label="100waage_explosion")


if __name__ == "__main__":
    wanne()
    blende()
    schale()
    schale_druck()
    blende_druck()
    kappen()
    baugruppe()
    explosion()
