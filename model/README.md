# Gehäuse (3D-Druck)

Gehäuse Rev. 2 für Haupt- und Front-Platine, parametrisch in build123d (`src/gehaeuse.py`, text-to-cad).
Gedruckt wird auf einem Bambu Lab P2S in PLA mit drei Farben und nur wenigen Farbwechseln.

| Datei                                | Inhalt                                                                                                                                                                                                                      |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/gehaeuse.py`                    | Modell: Wanne, Seitenblende, Wägeschale + Einleger, Abdeckkappen, Baugruppe mit Platinen, Explosionsdarstellung                                                                                                             |
| `platinen/*.step`                    | Platinen mit Bauteilen (Export aus KiCad, Ursprung 100/100 mm)                                                                                                                                                              |
| `druck/1_wanne_blende_P2S.gcode.3mf` | **Druckplatte 1**: Wanne und Seitenblende, PLA Matte Kohlschwarz, ca. 52 min, ca. 39 g                                                                                                                                      |
| `druck/2_schale_P2S.gcode.3mf`       | **Druckplatte 2**: Wägeschale und 2 Kappen in PLA Basic Sonnenblumen-Gelb, Einleger in PLA Matte Elfenbeinweiß, ca. 36 min, ca. 22 g + 1 g                                                                                  |
| `druck/stl/`                         | Einzelteile als STL, schon in Druckrichtung gedreht                                                                                                                                                                         |
| `export/`                            | Explosionsdarstellung (`explosion_vorn.png`, `explosion_hinten.png`), STEP der Teile, Baugruppe als GLB (die Baugruppe als STEP, 25 MB, ist nicht im Git: `cad model export <baugruppe-id> export/100waage_baugruppe.step`) |
| `tools/`                             | `export_druck.py` (STLs), `druck.sh` (Slicen mit der Kommandozeile von Bambu Studio), `bambu_presets.py`                                                                                                                    |
| `100Waage_test_Platine.3mf`          | altes Gehäuse für die Testplatine (Rev. 1)                                                                                                                                                                                  |

## Rev. 3 (Entwurf, `src/gehaeuse_rev3.py`)

Original-Prinzip aus Rev. 1: offene Wanne + flacher Deckel mit gleicher Grundfläche, der die ganze Oberseite abdeckt
(auch große Gefäße). Außen 96,8 × 70,7 × 25,8 mm (Schalterhebel steht 1,8 mm seitlich vor).

| Teil | Material | |
|---|---|---|
| Wanne | PLA Wood Walnuss | ein Teil, enge Öffnung USB-C (+0,6 mm), Schlitz für den Schalterhebel |
| Deckel | PLA Translucent (Lavender) | 5 mm, 1-mm-Tasche mit 5 mm Rand, LEDs scheinen durch |
| Auflage | TPU for AMS Schwarz | 1 mm, klemmt im 0,3-mm-Hinterschnitt der Tasche, deckt die Deckelschrauben |

Zusammenbau: Front-Platine auf J1 → Platinen 5,3 mm nach rechts versetzt senkrecht einsetzen und nach links schieben
(USB-C und Schalterhebel gleiten durch die Wand) → 2× M2,5×5 → Wägezelle CZL-611RD mit 2× M4×10 von unten
(runde Löcher 5,5 / 15,5 mm vom Zellenende) → Akku → Deckel mit 2× M4×6 → Auflage eindrücken. Schalter SW1 ist dafür
der SK12D07VG5 (Hebel 5 mm, C431548).

Prüfungen: `cad run tools/check_einbau.py` (Einbauweg mit den echten Platinen-Modellen, Gegenprobe ohne Versatz),
`cad run tools/check_rev3.py` (Überschneidungen, Überlastweg 0,5 mm, Gewindelänge). Exporte: `export/rev3/`.
Druckdateien (3MF) für Rev. 3 fehlen noch.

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

![Explosionsdarstellung von vorn](export/explosion_vorn.png)

Von unten nach oben in Einbaureihenfolge: Gummifüße und M4×10, Wanne, beide Platinen zusammengesteckt (mit OLED
und Touchmodulen), M2,5-Schrauben und Akku, Wägezelle, links die Seitenblende, Wägeschale mit M4×6 und Kappen.
Ansicht von hinten: [`export/explosion_hinten.png`](export/explosion_hinten.png). Neu rendern:
`cad model snapshot <explosion-id> export/explosion_vorn.png --preview --camera 150:20` (hinten `330:20`).

Kauf-Teile für 10 Geräte stehen in [`pcb/fertigung/Einkaufsliste.md`](../pcb/fertigung/Einkaufsliste.md).
Pro Gerät braucht man:

- 3 Schrauben M2,5×5 für Kunststoff
- 2 Schrauben M4×10 und 2 M4×6 mit Linsenkopf (ISO 7380)
- 4 Gummifüße Ø 8 mm
- 2 TTP223-Module mit je einer geraden Stiftleiste 1×3

Vorbereitung der Front-Platine: Die Touchmodule kommen **vorn** auf die Front-Platine, die Sensorseite nach außen
und die Bauteilseite zur Platine. Als Abstandshalter dient die Kunststoffleiste der Stiftleiste (2,5 mm).
Die Stifte vorn am Modul bündig kürzen. Pinfolge prüfen: von der Bauteilseite gesehen, Pins oben, GND I/O VCC
(auf der Platine beschriftet).

1. **Front-Platine** auf J1 der Hauptplatine stecken. Beide zusammen senkrecht in die Wanne setzen: OLED und
   Touchmodule gleiten von oben in ihre Taschen in der Vorderwand. Der Sockel für die Wägezelle ragt durch den
   Ausschnitt der Hauptplatine.
2. Hauptplatine mit 3× M2,5×5 auf die Dome schrauben.
3. **Wägezelle** von oben auf den Sockel legen (festes Ende links, über der Platine bleiben 1,5 mm Luft). Von unten
   mit 2× M4×10 durch die Langlöcher verschrauben. Die Langlöcher decken 4,5–7,5 mm und 17,5–21 mm vom Zellenende ab.
4. **Kabel** der Zelle an das JST-ZH-Kabel löten und in J6 stecken.
5. Akku 10440 einsetzen und die **Seitenblende** von oben in die Nuten schieben (Öffnungen für USB-C und Schalter).
6. **Wägeschale** aufsetzen und mit 2× M4×6 am freien Ende der Zelle verschrauben, dabei nicht zu fest ziehen.
   Die zwei **Kappen** in die Senkungen drücken (0,075 mm Spiel je Seite, sitzen sie zu locker: ein Tropfen Kleber).
7. **Gummifüße** in die Mulden am Boden kleben.

Die Schale hat rundum 0,8 mm Luft zur Wanne. Sie liegt nur auf der Zelle auf und setzt bei Überlast nach 0,5 mm
auf der Wanne auf. Vor den Touchmodulen bleiben 1,4 mm PLA; eine flache Mulde außen zeigt, wo man tippt. Die
WS2812-LEDs leuchten durch die weißen Fenster in der Schale.

## Annahmen

- **Wägezelle** 75×12,7×12,7 mm mit M4-Gewinden.
  - Die Lochabstände schwanken je nach Hersteller, deshalb gibt es Langlöcher.
  - Liegen die Löcher der Zelle außerhalb dieser Bereiche, `M4_SLOTS` in `gehaeuse.py` anpassen.
  - Der Sockel trägt die Zelle 26 mm weit. Berührt er bei der echten Zelle den Biegebereich (die Bohrung in der
    Mitte), den Sockel kürzen.
  - Der Überlastweg von 0,5 mm (`OVERLOAD`) passt zu einer 3-kg-Zelle; bei einer anderen Zelle anpassen.
- **OLED-Modul** 38×12 mm (Glas 30×10,8 mm).
- **TTP223-Module** 11×14 mm, Leiterplatte bis 1,6 mm dick, Bauteile unter 2,5 mm hoch (Abstandshalter).
- Die Prüfungen aus text-to-cad (`cad model dfm --process printing --technology fdm --material pla` und
  `cad model interference`) melden nichts außer dem Haltestift des Akkuhalters in der Platine, und der ist gewollt.
  Sie folgen allgemeiner FDM-Praxis und ersetzen keinen Probedruck.
