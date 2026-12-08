"""Gehäuse 100waage Rev. 3 für den 3D-Druck (Bambu P2S): Wanne (PLA Wood Walnuss), Deckel (PLA Matte Schwarz),
Auflage (TPU for AMS Schwarz).

Prinzip wie das Original-Gehäuse Rev. 1: offene Wanne und ein flacher Deckel mit gleicher Grundfläche, der nur auf dem
freien Ende der Wägezelle sitzt. Der Deckel deckt die ganze Oberseite ab (auch große Gefäße), oben eine 1-mm-Tasche mit
5 mm Rand; darin die zwei M4-Schrauben auf die Zelle und darüber eine eingeklemmte TPU-Auflage (0,3 mm Hinterschnitt).

Koordinaten wie gehaeuse.py (Rev. 2): Ursprung linke vordere Ecke der Hauptplatine, Y = 0 Vorderkante, Z ab Innenboden.

Einbau der Platinen (Front-Platine vorher auf J1 gesteckt): schräg einfädeln. Die Baugruppe wird um die obere linke
Ecke der Front-Platine (X 0, Z 18) gekippt, rechts ~16 Grad hoch, links abgesenkt, bis die Ecke an der linken Wand
liegt; dann rechts absenken. Dabei schwenken Schalterhebel und USB-C in ihre Öffnungen. Alle Aussparungen, die dieser
Weg braucht, sind aus dem Weg selbst berechnet (einbau_weg()); check_einbau.py prüft ihn mit den echten Platinen.

Check: cad model dfm "$ID" --process printing --technology fdm --material pla
"""
import math

import build123d as bd
from cad import model, xbf

# --- Platinen und Bauteile (wie Rev. 2, aus den Layout-Skripten / Platinen-STEPs) ---
BOARD_Z = 3.0
PCB_T = 1.6
FRONT_T = 1.6
FRONT_Z = (0.5, 18.0)
CELL = (5.0, 80.0, -36.35, -23.65)       # Wägezelle 75 x 12,7, festes Ende links
CELL_H = 12.7
CELL_Z0 = BOARD_Z + PCB_T + 1.5          # 6,1
CELL_Z1 = CELL_Z0 + CELL_H               # 18,8
CUTOUT = (0.0, 32.0, -37.5, -22.5)
HOLES_M25 = [(74.0, -20.0), (80.8, -56.4)]           # H1 H2 (H3 links entfällt: USB-C und Schalter halten links)
OLED_PCB = (18.5, 56.5, 5.0, 17.0)
OLED_GLASS = (20.0, 50.0, 5.6, 16.4)
OLED_PCB_T, OLED_GLASS_T = 1.2, 1.5
TOUCH = [(63.0, 11.0), (7.0, 11.0)]
TOUCH_W, TOUCH_Z = 11.0, (4.0, 18.0)
TOUCH_SPACER, TOUCH_PCB_MAX = 2.5, 1.6
TOUCH_PIN_Z = 16.5
USB = (-11.27, -2.33, 4.65, 7.91)        # Y0 Y1 Z0 Z1 des Steckergehäuses (Mund bei X = -1,28)
SWITCH = (-17.05, 7.45)                  # Hebel Y, Z
LEVER = (2.6, 4.8, 2.6)                  # Hebel ragt 2,6 über die Kante (STEP), Weg in Y 4,8, Höhe 2,6
LEDS = [(40.0, -17.6), (64.0, -42.0)]    # D6, D7
BT1 = (1.1, 62.9, -59.3, -46.8, 15.8)    # Akkuhalter mit Akku (X0 X1 Y0 Y1 Zmax)

# --- Gehäuse ---
WALL = 3.0
FRONT_WALL = 5.6           # Touch: Modul bis Y 6,0, davor 1,4 mm
FLOOR = 2.0
IN_X = (-0.2, 87.0)        # rechts 2 mm Luft: die untere rechte Ecke der Front-Platine schwenkt beim Einfädeln bis X 86,8 aus
IN_Y = (-60.3, FRONT_T + 0.2)
OUT_X = (IN_X[0] - WALL, IN_X[1] + WALL)
OUT_Y = (IN_Y[0] - WALL, IN_Y[1] + FRONT_WALL)
R_OUT = 5.0
OVERLOAD = 0.5             # Deckel setzt nach 0,5 mm auf den Wänden auf
LID_Z0 = CELL_Z1           # Deckel liegt direkt auf dem freien Zellenende
LID_T = 5.0
LID_Z1 = LID_Z0 + LID_T    # 23,8
TUB_TOP = LID_Z0 - OVERLOAD            # 18,3
POCKET_D, POCKET_RIM = 1.0, 5.0        # Tasche für die TPU-Auflage
UNDERCUT = 0.3                         # Hinterschnitt am Taschenrand (unten 0,6 mm breiter)
UNDERCUT_H = 0.6
DRIP = (0.8, 1.6, 0.8)                 # Tropfnase im Deckel: Rille 0,8..1,6 mm innen, 0,8 tief
FIXED_RECESS = 1.0                     # Deckel-Unterseite über dem festen Zellenende frei
CONTACT_L = 27.0                       # Auflage des Deckels auf dem freien Ende (wie Rev. 2)
M4_SLOTS = [(4.5, 7.5), (17.5, 21.0)]  # Lochmitten ab Zellenende (Langlöcher, Zellen streuen)
HEAD_D, HEAD_H = 7.6, 2.2              # ISO 7380 M4

TILT_MAX = 16.0            # Grad; ab ~14 Grad liegt der Schalterhebel innen
PIVOT = (0.0, FRONT_Z[1])  # obere linke Ecke der Front-Platine (X, Z)

COL_TUB = "#6b4a32"        # PLA Wood Walnuss
COL_LID = "#1d1d1d"        # PLA Matte Kohlschwarz
COL_TPU = "#3a3a3a"        # TPU for AMS Schwarz (im Bild heller, damit man es unterscheidet)
COL_SCREW = "#9aa0a6"


def rbox(x0, x1, y0, y1, z0, z1, r):
    sk = bd.RectangleRounded(x1 - x0, y1 - y0, r) if r > 0 else bd.Rectangle(x1 - x0, y1 - y0)
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.extrude(sk, z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def ring(off_out, off_in, z0, z1):
    """Umlaufender Ring parallel zur Außenkontur, off = Abstand nach innen."""
    x0, x1 = OUT_X; y0, y1 = OUT_Y
    a = rbox(x0 + off_out, x1 - off_out, y0 + off_out, y1 - off_out, z0, z1, R_OUT - off_out)
    b = rbox(x0 + off_in, x1 - off_in, y0 + off_in, y1 - off_in, z0 - 0.1, z1 + 0.1, R_OUT - off_in)
    return a - b


def slot_z(xa, xb, y, d, z0, z1):
    sk = bd.SlotCenterToCenter(xb - xa, d) if xb > xa else bd.Circle(d / 2)
    return bd.Pos((xa + xb) / 2, y, z0) * bd.extrude(sk, z1 - z0)


def cell_slots(fixed_end, d, z0, z1):
    yc = (CELL[2] + CELL[3]) / 2
    out = []
    for a, b in M4_SLOTS:
        xa, xb = (CELL[0] + a, CELL[0] + b) if fixed_end else (CELL[1] - b, CELL[1] - a)
        out.append(slot_z(xa, xb, yc, d, z0, z1))
    return out


# --- Einbauweg ---
def pose(theta, lift=0.0):
    """Lage der Platinen-Baugruppe: um PIVOT gekippt (rechts hoch), dann um lift angehoben."""
    px, pz = PIVOT
    return bd.Pos(px, 0, pz + lift) * bd.Rot(0, -theta, 0) * bd.Pos(-px, 0, -pz)


def huellen():
    """Vereinfachte Hülle der Platinen-Baugruppe (großzügig), nur für die Aussparungen des Einbauwegs."""
    s = box(0, 85.0, -60.0, 0.0, BOARD_Z - 0.1, BOARD_Z + PCB_T + 3.2)      # Platine, Bauteile oben
    s += box(-1.3, 8.0, -22.0, -2.0, BOARD_Z - 1.8, BOARD_Z)                 # Lötstifte SW1/J5 unten
    s -= box(CUTOUT[0] - 1, CUTOUT[1], CUTOUT[2], CUTOUT[3], 0, 20)
    s += box(BT1[0], BT1[1], BT1[2], BT1[3], BOARD_Z, BT1[4])
    s += box(0, 85.0, 0.0, FRONT_T, FRONT_Z[0], FRONT_Z[1])                   # Front-Platine
    fy = FRONT_T
    s += box(OLED_PCB[0] - 0.3, OLED_PCB[1] + 0.3, fy, fy + OLED_PCB_T + 0.2, OLED_PCB[2] - 0.3, OLED_PCB[3] + 0.3)
    s += box(OLED_GLASS[0] - 0.3, OLED_GLASS[1] + 0.3, fy, fy + OLED_PCB_T + OLED_GLASS_T + 0.4,
             OLED_GLASS[2] - 0.3, OLED_GLASS[3] + 0.3)
    for x, z in TOUCH:
        s += box(x - TOUCH_W / 2 - 0.3, x + TOUCH_W / 2 + 0.3, fy, fy + TOUCH_SPACER + TOUCH_PCB_MAX + 0.3,
                 TOUCH_Z[0] - 0.3, TOUCH_Z[1])
    y0, y1, z0, z1 = USB
    s += box(-1.28 - 0.3, 6.5, y0 - 0.3, y1 + 0.3, z0 - 0.3, z1 + 0.3)
    y, z = SWITCH
    s += box(-LEVER[0] - 0.3, 4.5, y - LEVER[1] / 2 - 0.3, y + LEVER[1] / 2 + 0.3, z - LEVER[2] / 2 - 0.3,
             z + LEVER[2] / 2 + 0.3)
    return s


def einbau_weg():
    """Raum, den die Baugruppe auf dem Weg braucht: von oben senkrecht in Schräglage, dann abkippen."""
    h = huellen()
    parts = [pose(TILT_MAX, lift) * h for lift in range(2, 31, 2)]
    t = TILT_MAX
    while t >= 0:
        parts.append(pose(t) * h)
        t -= 0.5
    sweep = parts[0]
    for p in parts[1:]:
        sweep += p
    return sweep


def _bboxes(shape):
    out = []
    for so in (shape.solids() if shape is not None else []):
        b = so.bounding_box()
        out.append([b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z])
    return out


def _merge(bbs, gap=1.5):
    """Boxen zusammenfassen, die sich in X überlappen oder näher als gap liegen (keine dünnen Stege)."""
    bbs = sorted(bbs)
    out = []
    for b in bbs:
        if out and b[0] < out[-1][1] + gap and b[2] < out[-1][3] + gap and b[3] > out[-1][2] - gap:
            o = out[-1]
            out[-1] = [min(o[0], b[0]), max(o[1], b[1]), min(o[2], b[2]), max(o[3], b[3]), min(o[4], b[4]), max(o[5], b[5])]
        else:
            out.append(list(b))
    return out


def einbau_taschen():
    """Aussparungen für den Einbauweg als saubere Quader (statt der gestuften Hülle des Weges):
    im Innenraum die Hülle selbst, in Vorder- und linker Wand je Bauteil ein Quader um den überstrichenen Raum,
    vorn nach oben offen. Die rechte Wand berührt der Weg nicht (Innenmaß)."""
    sw = einbau_weg()
    big = 200
    inner = box(IN_X[0], IN_X[1], IN_Y[0], IN_Y[1], -FLOOR - 1, big)
    out = sw & inner
    front = sw & box(IN_X[0] - 1, IN_X[1] + 1, IN_Y[1], big, -FLOOR - 1, TUB_TOP + 0.01)
    for b in _merge(_bboxes(front)):
        t = box(b[0] - 0.2, b[1] + 0.2, IN_Y[1] - 0.01, b[3] + 0.2, b[4] - 0.2, TUB_TOP + 1)
        out = t if out is None else out + t
    left = sw & box(-big, IN_X[0], IN_Y[0], IN_Y[1], -FLOOR - 1, TUB_TOP + 0.01)
    for b in _merge(_bboxes(left), gap=0.0):
        t = box(b[0] - 0.2, IN_X[0] + 0.01, b[2] - 0.2, b[3] + 0.2, b[4] - 0.2, b[5] + 0.2)
        out = out + t
    right = sw & box(IN_X[1], big, -big, big, -big, TUB_TOP + 0.01)
    assert right is None or right.volume < 1e-3, "Einbauweg berührt die rechte Wand"
    return out


# --- Wanne ---
def usb_pocket():
    y0, y1, z0, z1 = USB
    yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
    xo = OUT_X[0]
    hole = bd.Plane.YZ.offset(xo - 1) * bd.Pos(yc, zc) * bd.extrude(bd.RectangleRounded(y1 - y0 + 0.6, z1 - z0 + 0.6, 1.0), WALL + 2)
    pocket = bd.Plane.YZ.offset(xo - 1) * bd.Pos(yc, zc) * bd.extrude(bd.RectangleRounded(12.5, 7.0, 2.5), 1 + WALL - 1.0)
    return hole + pocket


def switch_recess():
    y, z = SWITCH
    xo = OUT_X[0]
    slot = bd.Plane.YZ.offset(xo - 1) * bd.Pos(y, z) * bd.extrude(bd.RectangleRounded(LEVER[1] + 0.4, LEVER[2] + 0.4, 0.6), WALL + 2)
    rec = bd.Plane.YZ.offset(xo - 1) * bd.Pos(y, z) * bd.extrude(bd.RectangleRounded(12.0, 7.0, 2.0), 1.0 + 1.6)
    return slot + rec


def wanne_body():
    x0, x1 = OUT_X; y0, y1 = OUT_Y
    shell = rbox(x0, x1, y0, y1, -FLOOR, TUB_TOP, R_OUT)
    shell = shell.chamfer(0.8, None, shell.edges().group_by(bd.Axis.Z)[0])     # Unterkante gefast
    body = shell - box(IN_X[0], IN_X[1], IN_Y[0], IN_Y[1], 0, TUB_TOP + 1)
    # Auflagen und Schraubdome (M2,5 x 5 selbstschneidend) für die Hauptplatine
    for x, y in HOLES_M25:
        body += bd.Pos(x, y, 0) * bd.Cylinder(2.9, BOARD_Z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        body -= bd.Pos(x, y, -0.8) * bd.Cylinder(1.1, BOARD_Z + 0.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for x, y in ((40.0, -53.0), (60.0, -6.0), (8.0, -45.0), (45.0, -40.0)):
        body += bd.Pos(x, y, 0) * bd.Cylinder(2.0, BOARD_Z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Sockel für das feste Ende der Wägezelle, durch die Platinenaussparung
    body += box(CELL[0] - 0.5, CELL[0] + 26.0, CELL[2], CELL[3], 0, CELL_Z0)
    for s in cell_slots(True, 4.4, -FLOOR - 1, CELL_Z0 + 1):
        body -= s
    for s in cell_slots(True, 7.9, -FLOOR - 1, 0.5):      # Linsenkopf M4 x 10 von unten
        body -= s
    # Sichtfenster für das OLED mit Fase nach außen
    cx = (OLED_GLASS[0] + OLED_GLASS[1]) / 2; cz = (OLED_GLASS[2] + OLED_GLASS[3]) / 2
    wy0 = FRONT_T + OLED_PCB_T + OLED_GLASS_T + 0.2
    skin = OUT_Y[1] - wy0
    body -= bd.loft([bd.Plane.XZ.offset(-(wy0 - 0.01)) * bd.Pos(cx, cz) * bd.Rectangle(26.0, 8.0),
                     bd.Plane.XZ.offset(-(OUT_Y[1] + 0.01)) * bd.Pos(cx, cz) * bd.Rectangle(26.0 + 2 * skin, 8.0 + 2 * skin)])
    # Touch-Markierung außen (0,4 tief)
    for x, z in TOUCH:
        body -= bd.Plane.XZ.offset(-(OUT_Y[1] - 0.4)) * bd.Pos(x, z - 1.0) * bd.extrude(bd.Circle(5.0), -1.0)
    body -= usb_pocket()
    body -= switch_recess()
    # Raum für den Einbauweg der Platinen
    body -= einbau_taschen()
    # Gummifüße (8 mm)
    for x in (OUT_X[0] + 9, OUT_X[1] - 9):
        for y in (OUT_Y[0] + 9, OUT_Y[1] - 9):
            body -= bd.Pos(x, y, -FLOOR - 0.01) * bd.Cylinder(4.5, 0.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return body


# --- Deckel und Auflage ---
def pocket_outline(extra=0.0):
    x0, x1 = OUT_X; y0, y1 = OUT_Y
    o = POCKET_RIM - extra
    return x0 + o, x1 - o, y0 + o, y1 - o, R_OUT - min(o, R_OUT - 1.0)


def deckel_body():
    x0, x1 = OUT_X; y0, y1 = OUT_Y
    lid = rbox(x0, x1, y0, y1, LID_Z0, LID_Z1, R_OUT)
    lid = lid.fillet(1.2, lid.edges().group_by(bd.Axis.Z)[-1])
    # Tasche mit Hinterschnitt: oben (0,4) Rand 5,0, unten (0,6) 0,3 breiter
    a0, a1, b0, b1, r = pocket_outline()
    lid -= rbox(a0, a1, b0, b1, LID_Z1 - POCKET_D + UNDERCUT_H - 0.01, LID_Z1 + 0.1, r)
    a0, a1, b0, b1, r = pocket_outline(UNDERCUT)
    lid -= rbox(a0, a1, b0, b1, LID_Z1 - POCKET_D, LID_Z1 - POCKET_D + UNDERCUT_H, r + UNDERCUT)
    # Tropfnase: Rille in der Unterseite nahe der Kante, Flüssigkeit tropft dort ab statt in die Fuge zu ziehen
    lid -= ring(DRIP[0], DRIP[1], LID_Z0 - 0.1, LID_Z0 + DRIP[2])
    # Unterseite frei über dem festen Zellenende (liegt nur auf dem freien Ende auf)
    lid -= box(CELL[0] - 2.0, CELL[1] - CONTACT_L, CELL[2] - 1.5, CELL[3] + 1.5, LID_Z0 - 0.1, LID_Z0 + FIXED_RECESS)
    # M4 x 6 Linsenkopf in Langlöchern, Kopf unter der Auflage
    floor_z = LID_Z1 - POCKET_D
    for s in cell_slots(False, 4.4, LID_Z0 - 1, LID_Z1):
        lid -= s
    for s in cell_slots(False, HEAD_D + 0.6, floor_z - HEAD_H - 0.1, LID_Z1):
        lid -= s
    # Lichtfenster über den LEDs
    for x, y in LEDS:
        lid -= bd.Pos(x, y, LID_Z0 - 1) * bd.Cylinder(2.5, LID_T + 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return lid


def auflage_body():
    """TPU-Auflage 1,0 mm: unten 0,6 mm in den Hinterschnitt (0,05 Luft), oben 0,4 mm im Rand (0,05 Luft)."""
    a0, a1, b0, b1, r = pocket_outline(UNDERCUT - 0.05)
    z0 = LID_Z1 - POCKET_D
    t = rbox(a0, a1, b0, b1, z0, z0 + UNDERCUT_H, r + UNDERCUT - 0.05)
    a0, a1, b0, b1, r = pocket_outline(-0.05)
    t += rbox(a0, a1, b0, b1, z0 + UNDERCUT_H - 0.01, LID_Z1, r)
    for x, y in LEDS:
        t -= bd.Pos(x, y, z0 - 1) * bd.Cylinder(2.5, 3, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return t


@model
def wanne3():
    w = wanne_body()
    w.label = "wanne"; w.color = COL_TUB
    return w


@model
def deckel3():
    d = deckel_body()
    d.label = "deckel"; d.color = COL_LID
    return d


@model
def auflage3():
    t = auflage_body()
    t.label = "auflage"; t.color = COL_TPU
    return t


def platinen():
    haupt = bd.Pos(0, 0, BOARD_Z) * xbf.read("platinen/hauptplatine.xbf")
    haupt.label = "hauptplatine"
    front = xbf.read("platinen/frontplatine.xbf")
    loc = bd.Location(bd.Plane(origin=(85.0, 0.0, 18.0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)))
    front = loc * front
    front.label = "frontplatine"
    return haupt, front


def stand_ins():
    cell = box(CELL[0], CELL[1], CELL[2], CELL[3], CELL_Z0, CELL_Z1)
    cell.label = "waegezelle"; cell.color = "#b8bcc2"
    fy = FRONT_T
    oled = box(OLED_PCB[0], OLED_PCB[1], fy, fy + OLED_PCB_T, OLED_PCB[2], OLED_PCB[3]) + \
        box(OLED_GLASS[0], OLED_GLASS[1], fy + OLED_PCB_T, fy + OLED_PCB_T + OLED_GLASS_T, OLED_GLASS[2], OLED_GLASS[3])
    oled.label = "oled"; oled.color = "#2b4a7a"
    touch = []
    for i, (x, z) in enumerate(TOUCH):
        y0 = FRONT_T + TOUCH_SPACER
        t = box(x - TOUCH_W / 2, x + TOUCH_W / 2, y0, y0 + 1.0, TOUCH_Z[0], TOUCH_Z[1])
        t += box(x - 3.8, x + 3.8, FRONT_T, y0, TOUCH_PIN_Z - 1.25, TOUCH_PIN_Z + 1.25)
        t.label = f"ttp223_{i + 1}"; t.color = "#c03030"
        touch.append(t)
    return [cell, oled] + touch


@model
def baugruppe3():
    haupt, front = platinen()
    st = stand_ins()
    return bd.Compound(children=[wanne3().shape, deckel3().shape, auflage3().shape, haupt, front] + st,
                       label="100waage_rev3")


@model
def einbau3():
    """Platinen-Baugruppe auf halbem Einbauweg (8 Grad gekippt), Wanne geschnitten (vordere Hälfte weg)."""
    haupt, front = platinen()
    st = stand_ins()
    oled, touch = st[1], st[2:]
    grp = [pose(8.0) * p for p in [haupt, front, oled] + touch]
    w = wanne3().shape
    w = w - box(OUT_X[0] - 1, OUT_X[1] + 1, -12.0, OUT_Y[1] + 1, -FLOOR - 1, 40)
    w.label = "wanne_schnitt"; w.color = COL_TUB
    return bd.Compound(children=[w] + grp, label="einbau")


if __name__ == "__main__":
    wanne3()
    deckel3()
    auflage3()
    baugruppe3()
    einbau3()
