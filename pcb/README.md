# Platinen (KiCad 10), Rev. 2

Zwei Platinen:

- **Hauptplatine** (85×60 mm, 4 Lagen): ESP32-C3-MINI-1, HX711, Laden und Schutz für den Li-Ion-Akku 10440, Buzzer, 2× WS2812
- **Front-Platine** (85×17,5 mm, 2 Lagen): OLED 0,91" und zwei TTP223-Touchmodule; auf J1 der Hauptplatine gesteckt

Stand nach dem Review (2026-12-07):

- Keine Lade-LEDs mehr: CHRG/STDBY des TP4056 gehen über einen Teiler (47k/10k/100k) an GPIO3/GPIO20,
  den Ladestatus zeigt das Display.
- GPIO2 (Strapping-Pin) schaltet die LED-Versorgung (LED_EN), GPIO4 liefert die WS2812-Daten (LED_DIN).
- JP1 ist offen: HX711 mit 10 Messungen/s. Für 80/s mit Lötzinn brücken.
- Ladestrom 120 mA (R2 10k). Am Buzzer-Transistor sitzt ein Pull-down (R28).
- Touchmodule vorn auf der Front-Platine, Sensor nach außen. Vor der ESP-Antenne liegt auf der Front-Platine eine
  Kupfer-Sperrfläche, das nächste Touchmodul sitzt über 10 mm daneben.

## Pinbelegung ESP32-C3 (Rev. 2)

Die Firmware in `firmware/` ist noch für den Aufbau mit ESP32-C3 Super Mini (Rev. 1) geschrieben. Für Rev. 2 gilt:

| Funktion             | GPIO    | Netz                | Hinweis                                                    |
| -------------------- | ------- | ------------------- | ---------------------------------------------------------- |
| OLED SDA / SCL       | 8 / 9   | DP_SDA / DP_SCK     |                                                            |
| HX711 DAT / CLK      | 7 / 6   | HX_DAT / HX_CLK     | CLK im Deep-Sleep per GPIO-Hold high halten                |
| Touch links / rechts | 5 / 1   | TOUCH_L / TOUCH_R   | TTP223, aktiv high, Wake-up-Quelle                         |
| Akkuspannung (ADC)   | 0       | BAT_SENSE           | Spannungsteiler                                            |
| Laden / voll         | 3 / 20  | CHRG_IO / STDBY_IO  | aktiv low (TP4056 über Teiler), ohne USB beide high        |
| LED-Versorgung       | 2       | LED_EN              | low = WS2812 an (R19 hält GPIO2 beim Reset high, LEDs aus) |
| LED-Daten            | 4       | LED_DIN             | 2× WS2812                                                  |
| Buzzer               | 10      | Buzzer              | high = an, R28 Pull-down                                   |
| USB D− / D+          | 18 / 19 | USB_DNEG / USB_DPOS | USB-Serial-JTAG des ESP32-C3                               |
| Debug-UART TX        | 21      | DBG_TX              | Testpunkt                                                  |

## Dateien

| Ordner/Datei                          | Inhalt                                                                                            |
| ------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `hauptplatine/hauptplatine.kicad_pro` | Hauptplatine: Schaltplan (Unterpläne `hx711`, `buzzer`, `status`), Layout, `hauptplatine_bom.csv` |
| `frontplatine/frontplatine.kicad_pro` | Front-Platine: Schaltplan, Layout, `frontplatine_bom.csv`                                         |
| `lib/`                                | Projektbibliothek `waage` (Symbole, Footprints, 3D-Modelle)                                       |
| `Bauteil-Bibliothek.md`               | Gewählte Bauteile mit LCSC-Nummern und Begründung                                                 |
| `fertigung/`                          | **Bestelldateien**, siehe unten                                                                   |
| `tools/`                              | Skripte für Platzierung, Routing (text-to-cad), Fertigung und Einkauf                             |

## Bestellen und Bestücken

Bestückt wird von Hand mit Schablone, deshalb ohne Bestückservice. Aufgeschmolzen wird auf einer Hotplate oder mit Heißluft:
Das ESP-Modul (Pads unten) und das Massepad des TP4056 lassen sich nicht mit dem Lötkolben löten.

| Datei in `fertigung/`     | Zweck                                                                                                             |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `hauptplatine-gerber.zip` | Gerber und Bohrdaten der Hauptplatine für JLCPCB (enthält auch die Pastenlage für die Schablone). Oberfläche ENIG |
| `frontplatine-gerber.zip` | Gerber und Bohrdaten der Front-Platine                                                                            |
| `Einkaufsliste.md`        | Alles für 10 Geräte: Einstellungen bei JLC, Bauteile von LCSC, Teile anderer Händler, Filament                    |
| `lcsc-warenkorb.csv`      | LCSC-Warenkorb zum Hochladen (BOM Tool)                                                                           |
| `hauptplatine_ibom.html`  | Interaktive Bestückungshilfe (im Browser öffnen, Teile abhaken)                                                   |
| `hauptplatine-pos.csv`    | Bauteilpositionen (falls doch bestückt wird)                                                                      |

Neu erzeugen (Docker-Image `kicad/kicad:10.0`):

```sh
cd pcb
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
  - `lib_footprint_mismatch` bei BT1/U6 (lokal angepasste Footprints).
  - Bestückungsdruck an der Kante (6×).

## Externe Bibliotheken

Der Schaltplan enthält Kopien aller Symbole und Footprints. Nur „Aus Bibliothek aktualisieren“ braucht
`PCM_Espressif` (ESP32-C3-MINI-1) aus dem Plugin and Content Manager von KiCad.
