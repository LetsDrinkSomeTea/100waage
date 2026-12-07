# Platinen (KiCad 10), Rev. 2

Zwei Platinen:

- **Hauptplatine** (85×60 mm, 4 Lagen): ESP32-C3-MINI-1, HX711, Laden und Schutz für den Li-Ion-Akku 10440, Buzzer, 2× WS2812
- **Front-Platine** (85×17,5 mm, 2 Lagen): OLED 0,91" und zwei TTP223-Touchmodule; auf J1 der Hauptplatine gesteckt

| Ordner/Datei | Inhalt |
| --- | --- |
| `hauptplatine/hauptplatine.kicad_pro` | Hauptplatine: Schaltplan (Unterpläne `hx711`, `buzzer`, `status`), Layout, `hauptplatine_bom.csv` |
| `frontplatine/frontplatine.kicad_pro` | Front-Platine: Schaltplan, Layout, `frontplatine_bom.csv` |
| `lib/` | Projektbibliothek `waage` (Symbole, Footprints, 3D-Modelle) |
| `Bauteil-Bibliothek.md` | Gewählte Bauteile mit LCSC-Nummern und Begründung |
| `fertigung/` | **Bestelldateien**, siehe unten |
| `tools/` | Skripte für Platzierung, Routing (text-to-cad), Fertigung und Einkauf |

## Bestellen und Bestücken

Bestückt wird von Hand mit Schablone, deshalb ohne Bestückservice.

| Datei in `fertigung/` | Zweck |
| --- | --- |
| `hauptplatine-gerber.zip` | Gerber und Bohrdaten der Hauptplatine für JLCPCB (enthält auch die Pastenlage für die Schablone) |
| `frontplatine-gerber.zip` | Gerber und Bohrdaten der Front-Platine |
| `Einkaufsliste.md` | Alles für 10 Geräte: Einstellungen bei JLC, Bauteile von LCSC, Teile anderer Händler, Filament |
| `lcsc-warenkorb.csv` | LCSC-Warenkorb zum Hochladen (BOM Tool) |
| `hauptplatine_ibom.html` | Interaktive Bestückungshilfe (im Browser öffnen, Teile abhaken) |
| `hauptplatine-pos.csv` | Bauteilpositionen (falls doch bestückt wird) |

Neu erzeugen (Docker-Image `kicad/kicad:10.0`):

```sh
cd pcb
sh tools/fertigung.sh        # Gerber, Bohrdaten, Positionen
python3 tools/einkauf.py     # Einkaufsliste und Warenkorb mit aktuellen LCSC-Preisen
```

## Prüfstand

DRC mit KiCad 10 und `--schematic-parity`: keine Fehler und keine offenen Verbindungen. Es bleiben Warnungen:

- Front-Platine: Der Bestückungsdruck der Touchmodule ragt 0,2 mm über den Rand. Beabsichtigt, denn die Module
  stehen 1,2 mm über die Platinenkante.
- `lib_footprint_mismatch` bei J3/J4: Die Keepouts der Module wurden auf der Platine angepasst.
- Hauptplatine:
  - `net_conflict` A2/A3/A10/A11/B2/B3/B10/B11 an J5. Das Symbol hat USB-3-Pins, die die 16-polige USB-2-Buchse nicht besitzt.
  - `lib_footprint_mismatch` bei BT1/U1 (lokal angepasste Footprints).
  - Bestückungsdruck an der Kante (5×).

## Externe Bibliotheken

Der Schaltplan enthält Kopien aller Symbole und Footprints. Nur „Aus Bibliothek aktualisieren“ braucht
`PCM_Espressif` (ESP32-C3-MINI-1) aus dem Plugin and Content Manager von KiCad.
