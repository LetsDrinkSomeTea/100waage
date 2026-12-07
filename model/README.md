# Gehäuse (3D-Druck)

Gehäuse Rev. 2 für Haupt- und Front-Platine, parametrisch in build123d (`src/gehaeuse.py`, text-to-cad).
Gedruckt wird auf einem Bambu Lab P2S in PLA mit drei Farben und nur wenigen Farbwechseln.

| Datei | Inhalt |
| --- | --- |
| `src/gehaeuse.py` | Modell: Wanne, Seitenblende, Wägeschale + Einleger, Abdeckkappen, Baugruppe mit Platinen |
| `platinen/*.step` | Platinen mit Bauteilen (Export aus KiCad, Ursprung 100/100 mm) |
| `druck/1_wanne_blende_P2S.gcode.3mf` | **Druckplatte 1**: Wanne und Seitenblende, PLA Matte Kohlschwarz, ca. 50 min, ca. 35 g |
| `druck/2_schale_P2S.gcode.3mf` | **Druckplatte 2**: Wägeschale und 2 Kappen in PLA Basic Sonnenblumen-Gelb, Einleger in PLA Matte Elfenbeinweiß, ca. 36 min, ca. 21 g + 1 g |
| `druck/stl/` | Einzelteile als STL, schon in Druckrichtung gedreht |
| `export/` | STEP der Teile und der Baugruppe, Baugruppe als GLB |
| `tools/` | `export_druck.py` (STLs), `druck.sh` (Slicen mit der Kommandozeile von Bambu Studio), `bambu_presets.py` |
| `100Waage_test_Platine.3mf` | altes Gehäuse für die Testplatine (Rev. 1) |

## Drucken

Die `.gcode.3mf` sind fertig gesliced mit dem Systemprofil „0.20mm Standard @BBL P2S“ (0,4-mm-Düse,
Textured PEI Plate, PLA 220 °C, Bett 55 °C). Abweichend vom Profil sind sie ohne Stützen und mit 3 Wandlinien gesliced.
Öffnen in Bambu Studio oder Bambu Connect und vor dem Druck prüfen:

- Drucker P2S und Druckplatte Textured PEI
- AMS-Zuordnung:
  - Platte 1: Filament 1 auf Schwarz
  - Platte 2: Filament 1 auf Gelb, Filament 2 auf Weiß
- Platte 2 wechselt die Farbe nur in den ersten 3 Lagen (3 Wechsel). Die Schale liegt mit der Oberseite auf dem Bett,
  der Einleger (Rahmenlinie, „100“, Lichtfenster) ist 0,6 mm in die Oberfläche eingelegt.

Die Dateien haben kein Vorschaubild (die Kommandozeile läuft ohne Grafik). Wer Einstellungen ändern will, öffnet
die STLs aus `druck/stl/` in Bambu Studio. Neu erzeugen:

```sh
cd model
cad run src/gehaeuse.py && cad run tools/export_druck.py   # Modell bauen, STLs schreiben
sh tools/druck.sh                                           # slicen (Bambu-Studio-AppImage unter ~/tools/bambu)
```

## Teile und Zusammenbau

Kauf-Teile für 10 Geräte stehen in [`pcb/fertigung/Einkaufsliste.md`](../pcb/fertigung/Einkaufsliste.md).
Pro Gerät braucht man:

- 3 Schrauben M2,5×5 für Kunststoff
- 2 Schrauben M4×10 und 2 M4×6 mit Linsenkopf (ISO 7380)
- 4 Gummifüße Ø 8 mm

1. **Wägezelle** von unten mit 2× M4×10 durch die Langlöcher im Boden an den Sockel schrauben (festes Ende, Kabelseite).
   Die Langlöcher decken 4,5–7,5 mm und 17,5–21 mm vom Zellenende ab.
2. **Kabel** der Zelle an das JST-ZH-Kabel löten und in J6 stecken.
3. **Front-Platine** auf J1 der Hauptplatine stecken. Beide zusammen senkrecht in die Wanne setzen: das OLED gleitet
   von oben in seinen Kanal hinter dem Fenster, die Wägezelle ragt durch den Ausschnitt der Hauptplatine.
4. Hauptplatine mit 3× M2,5×5 auf die Dome schrauben.
5. Akku 10440 einsetzen und die **Seitenblende** von oben in die Nuten schieben (Öffnungen für USB-C und Schalter).
6. **Wägeschale** aufsetzen und mit 2× M4×6 am freien Ende der Zelle verschrauben, dabei nicht zu fest ziehen.
   Die zwei **Kappen** in die Senkungen drücken.
7. **Gummifüße** in die Mulden am Boden kleben.

Die Schale hat rundum 0,8 mm Luft zur Wanne. Sie liegt nur auf der Zelle auf und schlägt bei Überlast nach 1,2 mm
auf der Wanne auf. Die Touch-Flächen sind 2,6 mm tiefe Mulden in der Frontwand, die WS2812-LEDs leuchten durch die
weißen Fenster in der Schale.

## Annahmen

- **Wägezelle** 75×12,7×12,7 mm mit M4-Gewinden.
  - Die Lochabstände schwanken je nach Hersteller, deshalb gibt es Langlöcher.
  - Liegen die Löcher der Zelle außerhalb dieser Bereiche, `M4_SLOTS` in `gehaeuse.py` anpassen.
- **OLED-Modul** 38×12 mm (Glas 30×10,8 mm).
- **TTP223-Module** ca. 11×15 mm, 2,7 mm dick.
- Die Prüfungen aus text-to-cad (`cad model dfm --process printing --technology fdm --material pla` und
  `cad model interference`) melden nichts außer dem Haltestift des Akkuhalters in der Platine, und der ist gewollt.
  Sie folgen allgemeiner FDM-Praxis und ersetzen keinen Probedruck.
