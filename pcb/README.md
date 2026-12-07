# Platine (KiCad)

KiCad-10-Projekt der Waagen-Platine: ESP32-C3-Mini-1, HX711, Li-Ion-Laden und
-Schutz, Buzzer. Öffnen mit `ESP32_und_Akku.kicad_pro`.

| Datei                                 | Inhalt                                         |
| ------------------------------------- | ---------------------------------------------- |
| `ESP32_und_Akku.kicad_sch`            | Hauptschaltplan                                |
| `hx711.kicad_sch`, `buzzer.kicad_sch` | Unterpläne                                     |
| `ESP32_und_Akku.kicad_pcb`            | Layout (4 Lagen)                               |
| `ESP32_und_Akku.csv`                  | Stückliste mit LCSC-Nummern                    |
| `*.kicad_sym`, `BiFi.pretty/`         | Projektbibliotheken (über `sym-/fp-lib-table`) |
| `fabrication-toolkit-options.json`    | Einstellungen des JLCPCB-Fabrication-Toolkits  |

## Externe Bibliotheken

Diese Bibliotheken stecken nicht im Repo. Schaltplan und Layout enthalten
Kopien der verwendeten Symbole und Footprints und öffnen sich auch ohne sie.
Nur „Aus Bibliothek aktualisieren“ braucht sie:

- `PCM_Espressif` (Symbol, Footprint und 3D-Modell ESP32-C3-MINI-1): Espressif-Bibliothek
  aus dem KiCad Plugin and Content Manager
- `FS8205A` (Symbol) und `Library` (Footprint „AAA Battery Holder“): lokale
  Bibliotheken

## Fertigungsdaten

Gerber, Bohrdaten, BOM und CPL für JLCPCB werden nicht versioniert, sondern
bei Bedarf mit dem Fabrication-Toolkit-Plugin aus dem Layout erzeugt.
