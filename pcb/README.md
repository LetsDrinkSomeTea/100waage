# Platinen (KiCad 10), Rev. 2

Zwei Platinen:

- **Hauptplatine** (85×60 mm, 4 Lagen): ESP32-C3-MINI-1, HX711, Laden und Schutz für den Li-Ion-Akku 10440, Buzzer, 2× WS2812
- **Front-Platine** (85×17,5 mm, 2 Lagen): OLED 0,91" und zwei TTP223-Touchmodule; auf J1 der Hauptplatine gesteckt

Symbole, Footprints und 3D-Modelle kommen aus der gemeinsamen Bibliothek [kicad-bibliothek](https://github.com/LetsDrinkSomeTea-Agent/kicad-bibliothek)
(Nickname `ldst`, Submodul `pcb/lib/ldst`). Repo daher mit `git clone --recursive` holen oder danach
`git submodule update --init`; ohne Submodul öffnet KiCad die Platinen ohne Footprint-Bibliothek und 3D-Modelle.

Stand nach dem Review (2026-12-07):

- Keine Lade-LEDs mehr: CHRG/STDBY des TP4056 gehen über einen Teiler (47k/10k/100k) an GPIO3/GPIO20,
  den Ladestatus zeigt das Display.
- WS2812 aus VSW (Akku 3,0–4,2 V bzw. USB ~4,65 V, hinter SW1) statt +3V3, weil die WS2812B-V6 mindestens 3,5 V
  brauchen (kicad-happy-Review). Q6 schaltet über den NPN-Treiber Q7 (LED_EN an GPIO4, high = an, R31 hält aus).
  GPIO2 (Strapping, R19 high) liefert die Daten (LED_DIN), U8 (SN74LV1T34, aus LED_VCC versorgt) hebt den Pegel.
- Bestückungsdruck nach JLCPCB-Standard: Schrift mindestens 1,0 mm hoch, 0,15 mm Strich (vorher teils 0,8 mm,
  das braucht den Hochpräzisionsdruck). C11, Q4 und R8 haben dafür keinen Platz für ihre Gruppennummer, sie stehen
  im Bestückungszettel.
- JP1 ist offen: HX711 mit 10 Messungen/s. Für 80/s mit Lötzinn brücken.
- Ladestrom ca. 235 mA (R2 5k1, TP4056: 1200 V / R_PROG), passend für 10440-Zellen ab ca. 300 mAh (≤ 0,8 C). Am Buzzer-Transistor sitzt ein Pull-down (R28).
- Touchmodule vorn auf der Front-Platine, Sensor nach außen. Vor der ESP-Antenne liegt auf der Front-Platine eine
  Kupfer-Sperrfläche, das nächste Touchmodul sitzt über 10 mm daneben.

## Pinbelegung ESP32-C3 (Rev. 2)

Die Firmware übernimmt diese Pins aus `firmware/waage/board.h` (Build-Profil `c3`).

| Funktion             | GPIO    | Netz                | Hinweis                                                        |
| -------------------- | ------- | ------------------- | -------------------------------------------------------------- |
| OLED SDA / SCL       | 8 / 9   | DP_SDA / DP_SCK     |                                                                |
| HX711 DAT / CLK      | 7 / 6   | HX_DAT / HX_CLK     | CLK im Deep-Sleep per GPIO-Hold high halten                    |
| Touch links / rechts | 5 / 1   | TOUCH_L / TOUCH_R   | TTP223, aktiv high, Wake-up-Quelle                             |
| Akkuspannung (ADC)   | 0       | BAT_SENSE           | Spannungsteiler                                                |
| Laden / voll         | 3 / 20  | CHRG_IO / STDBY_IO  | aktiv low (TP4056 über Teiler), ohne USB beide low             |
| LED-Versorgung       | 4       | LED_EN              | high = WS2812 an (Q7, R31 Pull-down: beim Booten/Schlafen aus) |
| LED-Daten            | 2       | LED_DIN             | 2× WS2812 über Pegelwandler U8; R19 hält GPIO2 beim Reset high |
| Buzzer               | 10      | Buzzer              | high = an, R28 Pull-down                                       |
| USB D− / D+          | 18 / 19 | USB_DNEG / USB_DPOS | USB-Serial-JTAG des ESP32-C3                                   |
| Debug-UART TX        | 21      | DBG_TX              | Testpunkt                                                      |

## Dateien

| Ordner/Datei                          | Inhalt                                                                                            |
| ------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `hauptplatine/hauptplatine.kicad_pro` | Hauptplatine: Schaltplan (Unterpläne `hx711`, `buzzer`, `status`), Layout, `hauptplatine_bom.csv` |
| `frontplatine/frontplatine.kicad_pro` | Front-Platine: Schaltplan, Layout, `frontplatine_bom.csv`                                         |
| `lib/ldst/`                           | Gemeinsame KiCad-Bibliothek `ldst` als git-Submodul (Symbole, Footprints, 3D-Modelle, JLC-Drehungen) |
| `Bauteil-Bibliothek.md`               | Gewählte Bauteile mit LCSC-Nummern und Begründung                                                 |
| `fertigung/`                          | **Bestelldateien**, siehe unten                                                                   |
| `tools/`                              | Skripte für Platzierung, Routing (text-to-cad), Fertigung und Einkauf                             |

## Bestellen und Bestücken

Bestückt wird von Hand mit Schablone, deshalb ohne Bestückservice. Aufgeschmolzen wird auf einer Hotplate oder mit Heißluft:
Das ESP-Modul (Pads unten) und das Massepad des TP4056 lassen sich nicht mit dem Lötkolben löten.

| Datei in `fertigung/`                                  | Zweck                                                                                                                        |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| `hauptplatine-gerber.zip`                              | Gerber und Bohrdaten der Hauptplatine für JLCPCB (enthält auch die Pastenlage für die Schablone). Oberfläche ENIG            |
| `frontplatine-gerber.zip`                              | Gerber und Bohrdaten der Front-Platine                                                                                       |
| `Einkaufsliste.md`                                     | Alles für 10 Geräte: Einstellungen bei JLC, Bauteile von LCSC, Teile anderer Händler, Filament                               |
| `lcsc-warenkorb.csv`                                   | LCSC-Warenkorb zum Hochladen (BOM Tool)                                                                                      |
| `hauptplatine-bestueckung.md`                          | Bestückungszettel: Nummer auf dem Bestückungsdruck → Wert, Bauform, Referenzen, LCSC                                         |
| `hauptplatine_ibom.html`                               | Interaktive Bestückungshilfe (im Browser öffnen, Teile abhaken)                                                              |
| `hauptplatine-pos.csv`                                 | Bauteilpositionen (falls doch bestückt wird)                                                                                 |
| `lcsc-bom-1-waage.csv`                                 | LCSC-Stückliste für genau ein Gerät                                                                                          |
| `hauptplatine-jlc-bom.csv`, `hauptplatine-jlc-cpl.csv` | Stückliste und Bestückungsdatei für eine Bestückung bei JLCPCB (`python3 tools/jlc_pcba.py`, nur SMD; `--tht` mit J1/J6/SW1) |
| `JLC-PCBA.md`                                          | Teileklasse (Basic/Extended), Lager und Preis bei JLC; Liste der Teile, deren Drehung in der JLC-Vorschau zu prüfen ist      |

**Bestückungsdruck:** Neben jedem Bauteil steht die Nummer seiner Teilegruppe. Gleiche Teile (Wert und Bauform) haben
dieselbe Zahl, z. B. alle 10k-Widerstände eine 6. Den Bestückungszettel daneben legen und gruppenweise bestücken.
Die Referenzen (R1, C2 …) liegen nur noch auf der Fab-Lage und in der iBOM. Auf der Rückseite stehen Titel,
Jumper-Hinweis und die Aderfarben der Wägezelle an J6.

**JLC-DFM:** Vias halten mindestens 0,15 mm (meist 0,2 mm) Abstand zu allen Pads, die Kupferflächen haben echte
Wärmefallen (Spalt 0,25 mm, Steg 0,4 mm). Eng umbaute GND-Pads sind massiv angeschlossen.

**Kosmetik:** Leiterbahnen laufen in 0/45/90 Grad; Stiche von Pads zu Vias sind ausgerichtet
(`tools/stiche_ausrichten.py`, jede Änderung mit DRC geprüft). Am ESP liegen die GND-Vias in einer geraden Reihe
neben den Pins 36–48 und über/unter der Mittelfläche (`tools/esp_gnd_vias.py`).

Neu erzeugen (Docker-Image `kicad/kicad:10.0`):

```sh
cd pcb
K="docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/p -w /p kicad/kicad:10.0"
$K python3 tools/dfm_fix.py hauptplatine/hauptplatine.kicad_pcb   # Vias weg von Pads, Wärmefallen (--check: nur prüfen)
$K python3 tools/silk.py hauptplatine/hauptplatine.kicad_pcb      # Gruppennummern, Bestückungszettel, Rückseite
$K python3 tools/zonen_fuellen.py hauptplatine/hauptplatine.kicad_pcb  # Kupferflächen neu füllen
sh tools/fertigung.sh        # Gerber, Bohrdaten, Positionen, Stücklisten, STEP für das Gehäuse
python3 tools/einkauf.py     # Einkaufsliste und Warenkorb mit aktuellen LCSC-Preisen
```

## Prüfstand

DRC mit KiCad 10 und `--schematic-parity`: keine Fehler und keine offenen Verbindungen. Es bleiben Warnungen:

- Front-Platine:
  - Bestückungsdruck der Touchmodule an der Oberkante (die Module schließen bündig mit der Platinenkante ab).
  - `lib_footprint_mismatch` bei J3/J4.
- Hauptplatine:
  - `net_conflict` A2/A3/A10/A11/B2/B3/B10/B11 an J5. Das Symbol hat USB-3-Pins, die die 16-polige USB-2-Buchse nicht besitzt.
  - `lib_footprint_mismatch` bei U6 (Pad 14 bewusst massiv an GND angebunden).
  - Bestückungsdruck an der Kante bei U6 und J5.

## Externe Bibliotheken

Der Schaltplan enthält Kopien aller Symbole und Footprints. Nur „Aus Bibliothek aktualisieren“ braucht
`PCM_Espressif` (ESP32-C3-MINI-1) aus dem Plugin and Content Manager von KiCad.
