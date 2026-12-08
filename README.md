# 100-Waage

Trinkspiel-Waage auf Basis eines ESP32-C3: Ziel ist, möglichst genau eine
vorgegebene Menge aus dem Glas zu trinken. Mehrere Waagen können im
Duell-Modus per Funk gegeneinander antreten. Technische Details stehen in [Specs.md](Specs.md).

## Repo-Struktur

| Ordner                   | Inhalt                                                          |
| ------------------------ | --------------------------------------------------------------- |
| [`firmware/`](firmware/) | Arduino-Sketch (`waage/`), Host-Tests, Docker-Build             |
| [`pcb/`](pcb/)           | KiCad-Projekt der Platine, siehe [pcb/README.md](pcb/README.md) |
| [`model/`](model/)       | 3D-Druck-Gehäuse, siehe [model/README.md](model/README.md)      |
| `tools/`, `.githooks/`   | Formatierung für das ganze Repo                                 |

## Hardware

Die Firmware auf diesem Stand läuft nur auf der eigenen Platine Rev. 2 ([`pcb/`](pcb/)). Die Pins stehen in
`firmware/waage/board.h`. Für den alten Aufbau mit Modulen (Rev. 1, ESP32-C3 Super Mini, ein Taster) gibt es den
Wartungszweig `v1` ab v1.6.1. Dort kommen nur noch Änderungen am Duell-Protokoll hinzu, damit v1-Waagen
mit Rev.-2-Waagen spielen können.

| Komponente | Rev. 2                                                        |
| ---------- | ------------------------------------------------------------- |
| MCU        | ESP32-C3-MINI-1                                               |
| Wägezelle  | HX711 (10 Messungen/s, 80/s mit gebrücktem JP1)               |
| Display    | SSD1306 OLED 128×32, I2C                                      |
| Bedienung  | zwei Touch-Tasten (TTP223), links und rechts                  |
| Akku       | Li-Ion 10440, Laden per USB-C (TP4056), Ladestatus im Display |
| Extras     | Buzzer, 2× WS2812 in der Waagschale                           |

| Funktion             | GPIO   |
| -------------------- | ------ |
| OLED SDA / SCL       | 8 / 9  |
| HX711 DAT / CLK      | 7 / 6  |
| Taste links / rechts | 5 / 1  |
| Akku-ADC             | 0      |
| Laden / voll         | 3 / 20 |
| LED-Versorgung/Daten | 4 / 2  |
| Buzzer               | 10     |

Details zur Platine: [pcb/README.md](pcb/README.md#pinbelegung-esp32-c3-rev-2).

## Bedienung

### Tasten

Zwei Touch-Tasten, jede kennt **Tippen** und **Halten** (Standard 0,6 s, im Admin 0,3–1,5 s). Beim Halten
füllt sich unten ein Balken, der Text zeigt, was beim Erreichen passiert. Ein Klick bestätigt jede Berührung,
ein Ton das Halten. Beide Tasten wecken die Waage aus dem Deep-Sleep.

| Taste            | Im Spiel                                                                                                               |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Links tippen     | Zurücksetzen **und tarieren** (immer, auch mit Glas auf der Waage)                                                     |
| Rechts tippen    | Infoseiten blättern: Bester Treffer, Schnellste, Runden, Stufen, letzte Runden, Akku, WLAN (falls an); nach 5 s zurück |
| Links halten     | **Ziel ändern**: links −, rechts +, halten = schnell; nach 2 s ohne Taste übernommen                                   |
| Rechts halten    | **Menü**                                                                                                               |
| Beide 2 s halten | **Ausschalten** (Deep-Sleep, sobald beide Tasten losgelassen sind)                                                     |

Im **Menü** blättert rechts tippen zum nächsten Punkt, links tippen ändert ihn. Links halten oder 10 s ohne
Taste schließt das Menü.

| Menüpunkt   | Links tippen                                                |
| ----------- | ----------------------------------------------------------- |
| Modus       | Game → Duell → Standard                                     |
| Ziel        | öffnet den Ziel-Editor                                      |
| Ziel in     | Gramm / Prozent                                             |
| Zufall      | an / aus                                                    |
| Klassik     | Klassik an bzw. zurück (siehe unten)                        |
| Glas        | Glas festlegen: automatisch → erstes Glas → … → automatisch |
| WLAN        | Config-AP an/aus, das Display zeigt den WLAN-Namen          |
| Ton         | aus / leise / laut                                          |
| Licht       | Helligkeit der LEDs in 20-%-Schritten, 0 = aus              |
| Info        | Firmware-Version und Akku                                   |
| Ausschalten | Deep-Sleep                                                  |

### Klassik

Wer mit den Einstellungen herumgespielt hat und wieder das klassische Spiel
will: im Menü `Klassik` wählen. Die Waage stellt dann auf Game-Modus, Ziel 100 g
(Firmware-Standard, in Gramm statt Prozent) und Zufall aus. Alles andere bleibt,
wie es ist.

Die vorherigen Einstellungen (Modus, Ziel, Prozent an/aus, Zufall an/aus)
merkt sich die Waage, auch über Deep-Sleep und Ausschalten. Nochmal `Klassik`
(das Menü zeigt dann `Zurück`) springt dorthin zurück, solange seitdem nichts an
Modus, Ziel, Prozent oder Zufall geändert wurde, ob per Taste oder im Web. Wie
beim Moduswechsel endet eine laufende Runde, die Waage tariert.

### Modi

| Modus    | Wofür                          | Funk     |
| -------- | ------------------------------ | -------- |
| Game     | Trinkspiel allein              | aus      |
| Duell    | Trinkspiel gegen andere Waagen | immer an |
| Standard | einfache Waage mit 0,1 g       | aus      |

Der Config-AP lässt sich in jedem Modus zuschalten (dafür läuft dann der Funk).
AP aus schaltet im Duell-Modus nur den AP ab, das Duell läuft weiter.

### Spiel (Game- und Duell-Modus)

1. Das Display zeigt das Ziel, z. B. `100.0g?` (🔀 = Zufallsziel).
2. Volles Glas aufstellen. Sobald es mindestens das Ziel wiegt und ruhig steht
   (0,5 s), erscheint `Bereit?` und ein Trinkspruch.
3. Glas abheben und trinken (Ladeanimation), dann zurückstellen.
4. Ergebnis: getrunkene Menge auf 0,01 g mit Bewertung, im Wechsel mit der Zeit.
   Die erste Nachkommastelle ist exakt, die zweite Glück.

| Abweichung vom Ziel | Bewertung  |
| ------------------- | ---------- |
| 0,00 g              | Perfekt!   |
| ≤ 0,10 g            | Not Bad!   |
| ≤ 1,00 g            | Ganz ok!   |
| zu wenig            | Schüchtern |
| zu viel             | Zu gierig! |

**Ergebnis stehen lassen:** Ein gutes Ergebnis (innerhalb des Auto-Reset-Bereichs,
Standard ±10 %) bleibt zum Prahlen stehen, bis jemand eine Taste drückt. Ein
schlechtes verschwindet, wenn das Glas abgehoben wird; die Waage tariert dabei
die leere Waage.

Wurde mit Glas tariert und das Glas danach weggenommen, nullt sich die leere
Waage nach 1 s selbst.

### Duell

Voraussetzung: Duell-Modus (Menü → Modus). Das
Symbol `Vs n` zeigt, wie viele andere Waagen im Duell-Modus sichtbar sind. Ist
keine da, spielt man ganz normal solo.

- Glas aufstellen → `Warte... 2/3 bereit`. Die Runde startet, sobald **alle**
  sichtbaren Waagen bereit sind. Das Ziel wird aus den Zielen der Teilnehmer
  gewürfelt.
- **Countdown** `3`, `2`, `1`, `Los!` (je 1 s, LEDs rot, rot, gelb, grün), dann
  steht das Ziel da. Wer das Glas vor `Los!` abhebt, macht einen **Fehlstart**:
  `Fehlstart!`, die Runde ist für diese Waage verloren (zählt wie Aufgeben).
- Nach dem eigenen Trinken erscheint sofort ein vorläufiger Platz (`~2. Platz`,
  im Wechsel mit `2/3 fertig`), final dann `2. Platz!`.
- Es gelten dieselben Regeln wie solo: gutes Ergebnis bleibt bis zur Taste,
  schlechtes verschwindet beim Abheben (frühestens 3 s nach dem Endergebnis).
- **Nicht warten wollen:** Glas während `Warte...` einfach abheben und
  trinken. Die Waage spielt dann solo, die anderen warten nicht mehr auf sie.
- Eine Waage, die nicht bereit ist (z. B. noch ihr Ergebnis zeigt), hält den Start
  auf; nach 60 s Warten spielt man solo. Ein Wechsel auf Solo wird mit `Solo!`
  angezeigt.
- Alle Waagen brauchen dasselbe Duell-Protokoll (v3, `0xD3`). v1-Waagen ab v1.6.1
  spielen mit; sie kennen den Countdown nicht und zeigen das Ziel sofort.

### Prozent-Ziel und Gläser

Statt eines Ziels in Gramm lässt sich im Menü oder im Web „Ziel in Prozent“ einschalten:
Getrunken werden soll ein Anteil vom Glasinhalt, z. B. 50 %. Das gilt nur im
Game-Modus; im Duell bleibt das Ziel in Gramm.

Dafür kennt die Waage die Leergewichte gängiger Gläser (Standard: Gläsle 0,3,
Halbe 0,4, Krügle 0,5) und erkennt beim Aufstellen, welches Glas draufsteht.
Bestimmt wird immer, angezeigt nur im Prozent-Modus:

| Display                | Bedeutung                                                           |
| ---------------------- | ------------------------------------------------------------------- |
| `50%?`                 | Ziel im Ruhezustand                                                 |
| `Krug 0,4` / `Bereit?` | Glas erkannt, Runde startet (Ziel = 50 % vom Inhalt jetzt)          |
| `Glas?`                | Glas passt zu keinem bekannten: leer auflegen oder im Web festlegen |
| Name als Hinweis       | leeres Glas erkannt                                                 |

Ergebnis im 3-s-Wechsel: getrunkene Prozent mit Bewertung, Ziel in Prozent und
Gramm, getrunkene Gramm mit Zeit. Die Bewertung rechnet wie immer in Gramm.

So wird das Glas bestimmt:

- **Ein schon benutztes Glas** (die Waage merkt sich die letzten 4, jedes mit
  seinem letzten Gewicht), wenn das Gewicht nicht höher ist als beim letzten
  Mal (plus Toleranz) und nicht unter dessen Leergewicht. Ein halb
  ausgetrunkener Krug wird so nie zur vollen Tulpe, und zu zweit oder zu dritt
  an einer Waage behält jedes Glas seinen Platz.
- **Tauschzeit** (Admin, Standard 5 min): Steht ein Glas innerhalb dieser Zeit
  wieder auf der Waage, wurde direkt weitergespielt und nichts dazwischen
  getrunken. Ist es dann leichter als zuletzt, ist es ein anderes Glas. Nach
  einer längeren Pause (oder nach dem Deep-Sleep) gilt leichter als „dazwischen
  getrunken“, also dasselbe Glas. 0 = aus.
- **Leeres Glas**, wenn das Gewicht einem Leergewicht entspricht.
- **Volles Glas** (nachgefüllt oder neues Glas): Inhalt zwischen 70 % und
  115 % der Füllmenge. Das zuletzt benutzte Glas bleibt, solange es höchstens
  10 Prozentpunkte schlechter passt als das beste andere. Passt gar keins, gilt
  das letzte Glas auch mit weniger Inhalt (leer erkannt, dann halb
  eingeschenkt). Sonst das einzige Glas, das überhaupt passt, weil alle
  anderen schon leer schwerer wären oder überlaufen würden.
- Im Web **festgelegt**: gilt bis zum Neustart (Deep-Sleep zählt nicht).

Was die Waage nicht erkennen kann:

- ein Glas, das sie noch nie voll gesehen hat und das halb voll so viel wiegt
  wie ein anderes volles (z. B. halb volles großes wie volles kleines Glas);
- ein Glas, das nicht in der Liste steht;
- innerhalb der Tauschzeit außerhalb der Waage getrunken, wenn das Gewicht dann
  zu einem anderen vollen Glas passt.

Dann das Glas einmal leer auflegen oder im Web festlegen.

### Standard-Modus

Einfache Waage mit 0,1 g Anzeige.

### Statistik

Die Waage zählt Runden, Perfekt / Not Bad / Ganz ok, den besten Treffer (kleinste
Abweichung), die schnellste Zeit (nur bis 10 % daneben) sowie Duelle und Siege.
Die Werte bleiben über Deep-Sleep und Updates erhalten.

- **Im Ergebnis:** Bei einem neuen besten Treffer oder einer neuen schnellsten
  Zeit wechselt das Ergebnis zusätzlich zu `Neuer Rekord!` bzw.
  `Schnellste Zeit!`.
- **Im Ruhezustand:** Steht 15 s kein Glas auf der Waage, zeigt das Display je
  4 s besten Treffer, schnellste Zeit, Runden, Stufen und die letzten Runden,
  danach 6 s das Ziel, dann wieder von vorn. Glas aufstellen oder Taste
  drücken bringt sofort das Ziel zurück. Abschaltbar auf der Startseite, die
  Zeiten sind im Admin-Bereich einstellbar.
- **Im Web:** Startseite mit allen Werten und den letzten 10 Runden seit dem
  Einschalten; zurücksetzen im Admin-Bereich.

### Symbole

| Symbol         | Bedeutung                                   |
| -------------- | ------------------------------------------- |
| 🔀 oben links  | Zufallsziel aktiv                           |
| WLAN-Bogen     | Config-Access-Point läuft                   |
| `Vs n`         | Duell-Modus, n andere Duell-Waagen sichtbar |
| Akku           | Ladezustand                                 |
| Akku mit `!`   | Akku unter 10 %                             |
| Akku mit Blitz | lädt per USB (voll: volles Symbol)          |

Beim Einstecken und wenn der Akku voll ist, zeigt das Display kurz „Lädt“ bzw.
„Akku voll“.

### Licht und Ton

| Situation                 | LEDs in der Schale                 | Buzzer                    |
| ------------------------- | ---------------------------------- | ------------------------- |
| Ruhe, Tara, Standard      | aus                                | –                         |
| Duell: warten             | schwach blau                       | –                         |
| Bereit                    | weiß                               | kurzer Ton                |
| Duell-Countdown           | rot, rot, gelb, grün               | Ton je Zahl, hoch bei Los |
| Fehlstart                 | rot                                | tiefer Ton                |
| Trinken                   | blau pulsierend                    | –                         |
| Ergebnis Perfekt          | grün                               | drei Töne                 |
| Ergebnis Not Bad / ok     | gelbgrün / gelb                    | ein Ton                   |
| Schüchtern / Zu gierig    | rot                                | tiefer Ton                |
| Duell gewonnen / verloren | grün / orange (aufgegeben: rot)    | drei Töne / tiefer Ton    |
| USB eingesteckt, lädt     | orange pulsierend (wenn sonst aus) | aufsteigend               |
| Akku voll                 | 60 s grün                          | zwei Töne                 |
| Akku schwach              | aus                                | zwei tiefe Töne           |

Ton und Licht lassen sich fein einstellen: am Gerät im Menü Lautstärke (aus/leise/laut) und Helligkeit, im
Admin-Bereich zusätzlich jedes Ereignis einzeln (Ton: Tastenklick, Start-Signal, Ergebnis, USB/Laden, Akku
schwach; Licht: Spielphase und Ergebnis, Duell-Countdown, Ladeanzeige). Standard: alles an, laut, Licht 60 %.

### Energie

- Nach `Deep-Sleep`-Minuten ohne Gewichtsänderung oder Tastendruck schläft die
  Waage, in jedem Zustand. Ausnahmen: der Config-AP läuft oder die eigene
  Duell-Runde ist noch nicht entschieden.
- Ausschalten von Hand: beide Tasten 2 s halten oder Menü → Ausschalten.
- Aufwecken mit einer der Tasten. Im Duell-Modus ist der Funk danach sofort wieder
  an, der Config-AP bleibt aus.
- Der Config-AP geht nach `AP-Auto-Aus` Minuten ohne Web-Zugriff aus. Im
  Duell-Modus läuft der Funk weiter.
- Der Duell-Modus braucht durch den Funk deutlich mehr Strom. Wer allein spielt,
  nimmt besser den Game-Modus.

## Weboberfläche

1. Menü (rechts halten) → WLAN, das Display zeigt den WLAN-Namen (`100-Waage-XXXX`, eindeutig pro Waage).
2. Mit dem Handy verbinden (offenes WLAN), die Seite öffnet sich als Captive
   Portal, sonst `http://192.168.4.1` bzw. `http://waage.local` aufrufen.

**Startseite:** Live-Status (Gewicht, Modus, Ziel, Akku), Einstellungen für
Modus (Game, Duell, Standard), Ziel (Gramm oder Prozent), Zufallsziel,
Display-Rotation und Info-Rotation, das erkannte Glas mit Auswahl zum
Festlegen und „wäre X g drin“ für jedes Glas, dazu die Statistik. Änderungen gelten sofort (Ziel und Zufall
während einer laufenden Runde ab der nächsten).

**Admin** (Passwort, Standard `admin`): WLAN-Name, Toleranz, Auto-Reset-Bereich, Tauschzeit,
Timeouts, Auto-Zero, Haltezeit der Tasten, Ton und Licht je Ereignis, Zeiten der Statistik-Anzeige, Passwort; alles ohne
Neustart. Außerdem:

- **Akku vorhanden:** für Waagen ohne Akku (Netzbetrieb) ausschalten; dann
  keine Akkumessung und kein Akkusymbol. Bei Netzbetrieb lohnt sich meist
  „Deep-Sleep 0 = nie“.
- **Akku-Abgleich:** Akkuspannung mit dem Multimeter an den Akkupolen messen
  (Funk an), eintragen, „Abgleichen“.
- **Waage kalibrieren:** Waage leeren → Start (tariert) → bekanntes Gewicht
  auflegen → Gewicht eintragen → „Messen“ → Gewicht entfernen.
- **Firmware-Update** (.bin), gesperrt während Spiel/Duell-Runde.
- **Gläser:** bearbeiten, löschen, neue anlegen (leer auflegen, „Aktuelles
  Gewicht übernehmen“, Name und Füllmenge). Standardgläser lassen sich
  zurücksetzen und gelöscht wiederherstellen. Gespeichert werden nur die
  Abweichungen; ein Firmware-Update bringt neue Standardgläser mit, eigene
  Änderungen bleiben. **„Als Firmware-Liste exportieren“** liefert
  `glasses_default.h`: nach `firmware/waage/` übernehmen, flashen, dann sind die Gläser auf
  allen Waagen Standard (doppelte Einträge fallen beim Start automatisch weg).
- **Statistik zurücksetzen** (mit Rückfrage). Nach einer Kalibrierung weist
  die Seite darauf hin, weil alte Werte dann nicht mehr vergleichbar sind.
- **Duell-Debug:** sichtbare Waagen und Rundentabelle.

Beim ersten Start der neuen Firmware werden Einstellungen und Kalibrierung aus
dem alten Speicherformat übernommen.

## Build

Feste Versionen (ESP32-Core 3.3.12, Bibliotheken) stehen in
`firmware/waage/sketch.yaml` (Profil `c3`).

```bash
./firmware/tools/gen_version.sh              # Firmware-Version aus git describe
arduino-cli compile --profile c3 firmware/waage
arduino-cli upload  --profile c3 -p /dev/ttyACM0 firmware/waage
```

Alternativ per Docker (ohne lokale Installation): `./firmware/compile.sh` → `firmware/build/waage.ino.bin`.
Das `.bin` läuft nur auf Rev. 2; Firmware für Rev.-1-Waagen kommt aus dem Zweig `v1`.

## Tests

Die Logik (`firmware/waage/*_core.*`) ist ohne Arduino auf dem PC testbar, inklusive
Simulation mehrerer Waagen mit Paketverlust:

```bash
./firmware/test/run.sh             # alle Host-Tests
SANITIZE=1 ./firmware/test/run.sh  # zusätzlich mit AddressSanitizer/UBSan
```

## Formatierung

C++ wird mit clang-format (`.clang-format`, LLVM-Stil, 80 Spalten) formatiert,
Markdown und YAML mit Prettier (`.prettierrc.yaml`). `tools/format.sh`
formatiert alles. Ein Pre-commit-Hook formatiert die gestagten Dateien:

```sh
git config core.hooksPath .githooks
```

## Lizenz

Nicht-kommerziell nutzbar, kommerzielle Nutzung auf Anfrage. Firmware und Werkzeuge: [PolyForm Noncommercial 1.0.0](LICENSES/PolyForm-Noncommercial-1.0.0.md),
Hardware (Platinen, Gehäuse) und Dokumentation: [CC BY-NC-SA 4.0](LICENSES/CC-BY-NC-SA-4.0.txt). Details, Ausnahmen und
frühere Versionen (bis v2.0.0 MIT): [LICENSE.md](LICENSE.md).
