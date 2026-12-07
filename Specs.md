# 100-Waage – Technische Spezifikation

Bedienung aus Nutzersicht: [README.md](README.md). Dieses Dokument beschreibt
das Verhalten der Firmware so, wie es im Code umgesetzt ist. Alle Zeiten sind
benannte Konstanten in ms; die Namen stehen in Klammern.

## Hardware

| Komponente | Details                                                                                                                                                       |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MCU        | ESP32-C3-MINI-1 (Profil `c3`, FQBN `esp32:esp32:esp32c3:CDCOnBoot=cdc,PartitionScheme=min_spiffs`)                                                            |
| Wägezelle  | HX711, 10 Samples/s (RATE-Pin auf GND). Ein auf 80 SPS umgelötetes Modul wird automatisch erkannt (gemessene Sample-Rate), alle Fenster sind in ms definiert. |
| Display    | SSD1306 128×32, I2C-Adresse `0x3C`, kein Reset-Pin (`OLED_RESET = -1`)                                                                                        |
| Tasten     | zwei TTP223 (links GPIO 5, rechts GPIO 1), aktiv high, beide Wake-up-Quellen                                                                                  |
| Akku       | Li-Ion mit Schutzschaltung (Tiefentladeschutz in Hardware), Spannungsteiler an GPIO 0 (470k/470k, Verhältnis 2,0)                                             |
| Laden      | TP4056, CHRG/STDBY über Teiler an GPIO 3/20                                                                                                                   |
| Licht, Ton | 2× WS2812 (Versorgung aus VSW per P-FET, geschaltet an GPIO 4, Daten GPIO 2), passiver Buzzer MLT-8530 an GPIO 10 (NPN, PWM)                                  |

Die Pins stehen in `board.h` (nur Rev. 2). Rev. 1 (ESP32-C3 Super Mini, ein
Taster, HX711 an GPIO 21/20) pflegt der Zweig `v1` ab v1.6.1; dort kommen nur
noch Änderungen am Duell-Protokoll hinzu.

| Funktion             | GPIO   |
| -------------------- | ------ |
| OLED SDA / SCL       | 8 / 9  |
| HX711 DAT / CLK      | 7 / 6  |
| Taste links / rechts | 5 / 1  |
| Akku-ADC             | 0      |
| CHRG / STDBY         | 3 / 20 |
| LED_EN / LED_DIN     | 4 / 2  |
| Buzzer               | 10     |

### Compile-Schalter

| Schalter               | Datei     | Wert    | Wirkung                                             |
| ---------------------- | --------- | ------- | --------------------------------------------------- |
| `RESET_CONFIG_ENABLED` | `app.cpp` | `false` | Werksreset: linke Taste beim Einschalten 3 s halten |

Ton und Licht sind keine Compile-Schalter mehr, sondern Einstellungen
(`soundLevel`/`soundMask`, `ledLevel`/`ledMask`).

## Modulstruktur

Muster: reine, Arduino-freie Kerne (`*_core.*`, auf dem PC getestet) und dünne
Adapter für die Hardware. Kein ISR, kein eigener Task; alles läuft aus `loop()`.
Einzige Ausnahme ist der ESP-NOW-Empfang (WiFi-Task), der Pakete nur in eine
Queue legt.

| Kern (rein)    | Inhalt                                                                                                                                                      |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `config_core`  | Config-Modell, Defaults, `sanitize` (Laden), `validate` (Web), Parser, UTF-8-Kürzung, AP-Name, Änderungsmaske, Import des alten EEPROM-Abbilds, Zufallsziel |
| `scale_core`   | Sample-Puffer, adaptiver Filter, Stabilität, nicht blockierende Tara, Nullung aus dem Fenster, Kalibrier-Assistent                                          |
| `game_core`    | Solo- und Duell-Ablauf, Bewertung, Ergebnisregeln, Auto-Zero/NegZero-Auslöser                                                                               |
| `duell_core`   | Duell-Protokoll v3: Nachrichtenformat, Rundentabelle, Merge, Ranking                                                                                        |
| `keys_core`    | zwei Tasten: Entprellung, Tippen/Halten/Wiederholen, Akkord beider Tasten, Fortschritt für den Haltebalken                                                  |
| `menu_core`    | Bedienzustände Spiel/Info/Menü/Ziel-Editor, Menüpunkte, Zeitlimits, Aktionen                                                                                |
| `battery_core` | Spannung → Prozent, Glättung, Hysterese, Warnung, Teiler-Abgleich                                                                                           |
| `charge_core`  | Ladestatus aus CHRG/STDBY, Entprellung, Toasts                                                                                                              |
| `led_core`     | Farben der WS2812 aus Spielbildschirm, Countdown und Ladestatus, Maske und Helligkeit                                                                       |
| `sound_core`   | Tonmuster, Ereignis-Bit je Ton, Abspieler für den Buzzer                                                                                                    |
| `power_core`   | wrap-sichere Zeiten, Sleep-Policy, AP-Auto-Aus                                                                                                              |
| `text_core`    | UTF-8 → CP437, Zeilenlayout, Zahlformate, Trinksprüche                                                                                                      |
| `stats_core`   | Statistik: Stufen, Bestwert, schnellste Zeit, Erfolg der Runde, Duell-Siege, Verlauf                                                                        |
| `glass_core`   | Gläserliste (Standard + Abweichungen, Speichern, Export als `glasses_default.h`), Glasbestimmung (Regeln 0–4)                                               |
| `ui_model`     | baut pro Loop ein vergleichbares Bild (Ebenen, Symbole, Texte)                                                                                              |
| `web_core`     | JSON-Writer, Cookie-Parser, konstantzeitiger Vergleich, Token, Login-Bremse                                                                                 |

| Adapter               | Inhalt                                                                     |
| --------------------- | -------------------------------------------------------------------------- |
| `waage.ino`           | nur `app_setup()` / `app_loop()`                                           |
| `app`                 | verbindet alle Module, Menü-Aktionen, Kalibrierung, OTA-Status, Deep-Sleep |
| `config`              | NVS-Speicher (Preferences), Import beim ersten Start                       |
| `scale`               | HX711-Ansteuerung, Sensorfehler, Power-Down                                |
| `battery`             | ADC-Messung                                                                |
| `board.h`             | Pinbelegung Rev. 2                                                         |
| `charge`              | Ladestatus-Pins lesen (alle 100 ms)                                        |
| `leds`                | WS2812 per RMT, Versorgung schalten                                        |
| `buzzer`              | Töne per LEDC-PWM                                                          |
| `stats`               | Statistik im NVS (Namespace `stats`), JSON für das Web                     |
| `glass`               | Gläser-Abweichungen im NVS (Namespace `glass`), Gedächtnis im RTC-Speicher |
| `glasses_default.h`   | Standardgläser der Firmware (Export aus dem Web)                           |
| `display` / `ui`      | Zeichenprimitive / rendert nur bei Änderung                                |
| `duell`               | ESP-NOW, Empfangs-Queue, Ausstieg mit Flush, `DuelPort` für `game_core`    |
| `radio`               | Funk- und AP-Lebenszyklus, verzögerter AP-Neustart und Reboot              |
| `web` / `web_pages.h` | Webserver, JSON-API, statische Seiten                                      |
| `version.h`           | `FW_VERSION` aus `version_gen.h` (erzeugt) oder `dev-<Datum>`              |

## Konfiguration

### Felder

| Feld                | Default            | Bereich                                                  | Web                 |
| ------------------- | ------------------ | -------------------------------------------------------- | ------------------- |
| `apSSID`            | `100-Waage-Config` | 1–32 Byte, keine Steuerzeichen                           | Admin               |
| `adminPassword`     | `admin`            | neu gesetzt: 4–31 Byte                                   | Admin               |
| `scaleFactor`       | 708                | endlich, \|f\| ≥ 1                                       | Kalibrier-Assistent |
| `goal`              | 100,0 g            | 1–5000 g, 0,1-g-Raster, ≥ `tolerance` + 1                | Start               |
| `tolerance`         | 10 g               | 0,5–100 g                                                | Admin               |
| `displayRotation`   | 0                  | 0 oder 2 (180°)                                          | Start               |
| `wifiTimeout`       | 10 min             | 0–255, 0 = nie                                           | Admin               |
| `sleepTimeout`      | 5 min              | 0–255, 0 = nie                                           | Admin               |
| `battDividerRatio`  | 2,0                | 1–6                                                      | Akku-Abgleich       |
| `batteryPresent`    | an                 | aus = Netzbetrieb (keine Messung, kein Symbol)           | Admin               |
| `scaleMode`         | Game               | Game / Duel / Standard (gespeichert 0 / 2 / 1)           | Start               |
| `autoResetRange`    | 10 %               | 0–100                                                    | Admin               |
| `autoZeroEnabled`   | an                 |                                                          | Admin               |
| `autoZeroThreshold` | 2 g                | 0,1–20 g, ≤ `tolerance`                                  | Admin               |
| `autoZeroDelay`     | 5 s                | 1–60                                                     | Admin               |
| `randomModeEnabled` | aus                |                                                          | Start               |
| `randomMin`         | 20 g               | wird auf [min(`tolerance` + 1, `goal`), `goal`] geklemmt | Start               |
| `goalPercent`       | aus                | Ziel in % vom Glasinhalt (nur Game-Modus)                | Start               |
| `goalPct`           | 50 %               | 1–100                                                    | Start               |
| `randomMinPct`      | 20 %               | wird auf [1, `goalPct`] geklemmt                         | Start               |
| `glassSwapMin`      | 5 min              | 0–60, 0 = aus (Tauschzeit der Glasbestimmung)            | Admin               |
| `statsRotation`     | an                 |                                                          | Start               |
| `statsAfterS`       | 15 s               | 1–255                                                    | Admin               |
| `statsStepS`        | 4 s                | 1–60                                                     | Admin               |
| `statsGoalS`        | 6 s                | 1–60                                                     | Admin               |
| `holdMs`            | 600 ms             | 300–1500 (Web in s: `holdS`)                             | Admin               |
| `soundLevel`        | 2                  | 0 aus, 1 leise, 2 laut                                   | Admin, Menü         |
| `soundMask`         | alle               | Bits Tasten 1, Start 2, Ergebnis 4, Laden 8, Akku 16     | Admin (`snd*`)      |
| `ledLevel`          | 60 %               | 0–100, 0 = aus                                           | Admin, Menü         |
| `ledMask`           | alle               | Bits Spiel 1, Countdown 2, Laden 4                       | Admin (`led*`)      |

Beim **Laden** klemmt `sanitize` jeden Wert in seinen Bereich und scheitert nie
(ein gültiger `scaleFactor` bleibt bit-genau). Aus dem **Web** prüft `validate`
strikt und lehnt mit deutscher Meldung und Feldnamen ab (HTTP 400); nur
`randomMin` wird geklemmt. Zahlen dürfen `,` als Dezimaltrenner haben, der ganze
String muss eine endliche Zahl sein.

Der wirksame AP-Name ist bei Default-SSID `100-Waage-XXXX` (letzte zwei
MAC-Bytes), damit mehrere Waagen unterscheidbar sind; sonst die SSID selbst.

### Speicher (NVS)

Namespace `waage`, ein Schlüssel pro Feld. `schema` (aktuell 1) wird zuletzt
geschrieben; fehlt er, gilt der Speicher als leer.

| Schlüssel   | Feld              | Schlüssel | Feld             |
| ----------- | ----------------- | --------- | ---------------- |
| `ssid`      | apSSID            | `pw`      | adminPassword    |
| `scale`     | scaleFactor       | `goal`    | goal             |
| `tol`       | tolerance         | `arRange` | autoResetRange   |
| `rot`       | displayRotation   | `wifiTo`  | wifiTimeout      |
| `sleepTo`   | sleepTimeout      | `battDiv` | battDividerRatio |
| `mode`      | scaleMode         | `azOn`    | autoZeroEnabled  |
| `azThr`     | autoZeroThreshold | `azDelay` | autoZeroDelay    |
| `rndOn`     | randomModeEnabled | `rndMin`  | randomMin        |
| `goalPctOn` | goalPercent       | `goalPct` | goalPct          |
| `rndMinPct` | randomMinPct      | `swapMin` | glassSwapMin     |
| `holdMs`    | holdMs            | `sndLvl`  | soundLevel       |
| `sndMask`   | soundMask         | `ledLvl`  | ledLevel         |
| `ledMask`   | ledMask           |           |                  |

`config_set` schreibt nur die geänderten Schlüssel (Änderungsmaske `cfg::diff`).

Der Klassik-Merker liegt im selben Namespace: `clsMode`, `clsGoal`, `clsPctOn`,
`clsRnd`, `clsRndMin`, zuletzt `clsOn` (gültig). Löschen schreibt nur
`clsOn = false`. Ungültige Werte fängt `sanitize` beim Zurückspringen ab.

### Migration vom alten Format

Beim ersten Start ohne `schema` wird das alte Abbild der Arduino-EEPROM-Emulation
(NVS-Namespace und -Key `eeprom`) **nur lesend** geöffnet und mit festen
Little-Endian-Offsets dekodiert (Magic `0xCD` = 136 Byte mit Zufallsfeldern,
`0xCC` = 132 Byte ohne). Danach `sanitize` und Schreiben ins neue Format. Das
alte Abbild bleibt unverändert, ein Downgrade ist also möglich. Ohne gültiges
Abbild gelten die Defaults. Ein Werksreset schreibt Defaults inklusive `schema`
(kein erneuter Import).

### Live-Übernahme

Änderungen gelten ohne Neustart:

| Änderung     | Wirkung                                                                                                                                 |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| Ziel, Zufall | im Game-Idle sofort (ohne Tara), sonst ab dem nächsten Reset                                                                            |
| Rotation     | sofort                                                                                                                                  |
| Modus        | wie am Gerät: Reset mit Tara, Duell verlassen und Ausstieg senden. Aus dem Web während Spiel, offener Runde, Kalibrierung oder OTA: 409 |
| Toleranz     | neue Stabilitätsschwelle                                                                                                                |
| Akku-Teiler  | Akku wird neu bewertet                                                                                                                  |
| SSID         | AP startet 1 s nach der Antwort neu, falls sich der wirksame Name ändert                                                                |
| Passwort     | alle Sitzungen ungültig, neu anmelden                                                                                                   |

## Waage

### Messung

`scale.cpp` fragt den HX711 per `is_ready()` ab (nie blockierend) und gibt jedes
Rohsample mit Zeitstempel an `scale::Core`. Gramm = (raw − offset) / factor,
wie in der HX711-Bibliothek.

- **Anzeige-Filter:** gleitendes Mittel über höchstens `DISPLAY_MS` = 1000 ms.
  Ein Sprung > `STEP_G` = 2 g startet die Glättung neu, damit Aufstellen und
  Abheben sofort sichtbar sind.
- **Stabilität:** die Samples der letzten `STABLE_MS` = 500 ms decken das
  Fenster ab und ihre Spanne (über ~100-ms-Mittel) ist ≤ `stableSpread`
  = max(1 g, `tolerance` / 5).
- **Sensorfehler:** kommt `NO_SAMPLE_MS` = 1000 ms lang kein Sample, gilt der
  Sensor als ausgefallen (Anzeige „Sensorfehler“, frühestens 2 s nach dem Start).
  Loop-Pausen über 500 ms (OTA, AP-Start) zählen nicht. Kommt der Sensor zurück,
  wird das Spiel zurückgesetzt und tariert. Ohne HX711 startet die Waage trotzdem.
- **Deep-Sleep:** HX711 `power_down()`, CLK-Pin per GPIO-Hold auf HIGH (der HX711
  bleibt im Schlaf aus); beim Start wird der Hold wieder gelöst.

### Tara und Nullung

Jede Tara ist nicht blockierend: `TARE_DISCARD_MS` = 100 ms verwerfen, dann
Offset = Mittel aus `TARE_MIN_SAMPLES` = 5 stabilen Samples (ca. 0,6 s bei
10 SPS), spätestens nach `TARE_MAX_MS` = 2000 ms mit dem Mittel aller
gesammelten Samples. Währenddessen pausiert das Spiel; das Display zeigt ohne
eigenen Hinweis den Idle-Bildschirm (Game/Duell: Ziel, Standard: 0.0g).

`game_core` fordert die Waage über `ScaleReq` an:

| Anforderung | Wann                                                                                              | Ausführung                                                                              |
| ----------- | ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `Tare`      | jeder Reset: Kurzdruck, Moduswechsel, Start, Sensor zurück, Ende der Kalibrierung                 | frische Tara                                                                            |
| `TareEmpty` | schlechtes Ergebnis, Glas abgehoben                                                               | Nullung aus dem Fenster (\|Mittel\| ≤ `tolerance`, Spanne ≤ `stableSpread`), sonst Tara |
| `AutoZero`  | Idle, \|w\| < `autoZeroThreshold`, stabil für `autoZeroDelay` s; danach Pause 3 × `autoZeroDelay` | Nullung aus dem Fenster (Mittel und Spanne ≤ Schwelle)                                  |
| `NegZero`   | Game-Idle, w < −`tolerance` und stabil für `NEGZERO_MS` = 1000 ms (mit Glas tariert, Glas weg)    | Nullung aus dem Fenster ohne Betragsgrenze                                              |

Die Nullung aus dem Fenster verschiebt den Offset sofort um das Mittel der
bereits geprüften Samples; sie blockiert nicht und nullt kein gerade
aufgestelltes Glas mit, weil sie ein stabiles Fenster verlangt.

Im Standard-Modus zeigt die Waage 0,0 g, solange Auto-Zero aktiv ist und
\|w\| < Schwelle.

### Kalibrier-Assistent

Gestartet aus dem Admin-Bereich (nicht während Spiel, Runde oder Sensorfehler):

1. **Prepare** – „Waage leeren“ für `CAL_PREPARE_MS` = 2 s.
2. **Taring** – Tara wie oben.
3. **WaitWeight** – bekanntes Gewicht auflegen, im Web eintragen, „Messen“
   (0,5–5000 g).
4. **Measuring** – bis stabil, spätestens `CAL_MEASURE_MAX_MS` = 5 s, dann Mittel.
   Rohdelta < 1000 Zählschritte → Fehler „kein Gewicht“.
5. **Done** – neuer Faktor gesetzt und gespeichert.
6. **RemoveWeight** – bis \|w\| < `tolerance` für 1 s, dann Reset mit Tara.

Timeout 120 s für Taring, WaitWeight und Measuring. Fehler und Abbruch stellen
Offset und Faktor wieder her. Ein Fehler steht 10 s auf dem Display
(`CAL_ERROR_SHOW_MS`), danach geht es mit Reset und Tara weiter, damit die Waage
nicht wach bleibt, wenn niemand quittiert. Jeder Reset (Kurzdruck, Moduswechsel,
Sensor zurück) bricht eine laufende Kalibrierung ab und tariert (liegt das
Gewicht noch, einfach erneut tarieren).

## Spielablauf (Game- und Duell-Modus)

### Zustände

Phasen `Idle → Ready → Drinking → Result`, im Duell zusätzlich
`Offline | WaitReady | WaitStart | Live`. Solange keine gültige Messung vorliegt
(Tara, Sensorfehler, Kalibrierung, OTA), ändert sich nichts.

| Übergang          | Bedingung (Konstante)                                                                                                                           |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Idle → Ready      | w ≥ Ziel und stabil 500 ms (`PLACE_STABLE_MS`); `fullWeight` = w                                                                                |
| Ready → Drinking  | w ≤ `fullWeight` − `tolerance` für 300 ms (`LIFT_MS`); Startzeit = erstes Unterschreiten, `emptyWeight` = w                                     |
| während Drinking  | `emptyWeight` wird nachgeführt, solange das Glas weg und stabil ist                                                                             |
| Drinking → Result | w ≥ `emptyWeight` + `tolerance` (Endzeit = erstes Überschreiten), dann stabil 500 ms (`RETURN_STABLE_MS`), spätestens 1500 ms (`RETURN_MAX_MS`) |
| Result → Idle     | siehe Ergebnisregeln                                                                                                                            |

Es wird immer ein volles Glas aufgestellt (kein Einschenken auf der Waage).

### Bewertung

Getrunken = `fullWeight` − Endgewicht, gerundet auf 0,01 g (Centigramm,
`toCg`). Die erste Nachkommastelle ist exakt, die zweite Glück. d = getrunken −
Ziel (beides in cg):

| d              | Bewertung  |
| -------------- | ---------- |
| 0              | Perfekt!   |
| \|d\| ≤ 0,10 g | Not Bad!   |
| \|d\| ≤ 1,00 g | Ganz ok!   |
| d < 0          | Schüchtern |
| d > 0          | Zu gierig! |

**Gut** heißt \|d\| ≤ `autoResetRange` % vom Ziel.

### Ergebnisregeln

- **Gut** bleibt zum Prahlen stehen, bis eine Taste gedrückt wird.
- **Schlecht** verschwindet, wenn das Glas abgehoben ist (w < `emptyWeight` +
  `tolerance` für 500 ms, `REMOVED_MS`); Reset mit `TareEmpty`.
- **Duell:** dieselben Regeln, aber ein schlechtes Ergebnis erst, wenn der Rang
  final ist und mindestens 3 s (`FINAL_MIN_SHOW_MS`) angezeigt wurde. Aufgegeben
  („Zu spät!“) zählt als schlecht.
- Wurde mit Glas tariert und das Glas danach weggenommen, greift NegZero.

### Zufallsziel

Bei jedem Reset wird neu gewürfelt: ganze Gramm in
[⌈max(`randomMin`, `tolerance` + 1)⌉, ⌊`goal`⌋], im Prozent-Modus ganze
Prozent in [`randomMinPct`, `goalPct`].

### Prozent-Ziel

Aktiv, wenn `goalPercent` an ist und der Modus Game ist (`cfg::percentGoal`);
im Duell gilt das Gramm-Ziel. Das Ziel ist ein Prozentwert.

- **Idle → Ready:** sobald das Glas bestimmt ist (siehe Glasbestimmung), mehr
  als `tolerance` Inhalt hat und ruhig steht. Ziel in Gramm = Prozent × Inhalt
  beim Aufstellen (absolutes Gewicht − Leergewicht, Schaum zählt mit).
- **Unbekanntes Glas:** kein Start, Anzeige `Glas?`.
- Bewertung und „gut“ wie immer in Gramm gegen das berechnete Ziel.
- **Anzeige:** Idle `50%?`; Ready 1,5 s (`GLASS_PROMPT_MS`) Glasname und
  „Bereit?“, dann Trinkspruch; Ergebnis im 3-s-Wechsel `49.9%` / Bewertung →
  `Ziel 50%` / `=148.20g` → Gramm / Zeit → ggf. Erfolg.
- **Statistik:** zählt wie Gramm-Runden (Abweichung in Gramm); bester Treffer
  merkt Prozent und Glas (`Ziel 50% Krug 0,4`), der Verlauf das Prozent-Ziel.

## Gläser

### Liste

Pro Glas: feste ID, Name (1–12 Zeichen, druckbares ASCII und ä ö ü Ä Ö Ü ß),
Leergewicht (1–3000 g), Nennfüllung (10–3000 g), höchstens 24 Gläser.

- **Standardgläser** stehen in `glasses_default.h` (IDs 1–999, nie
  wiederverwenden; `DEFAULT_NEXT_ID` = erste freie). Die Leergewichte sind
  gewogen.
- Im NVS (Namespace `glass`, Blob `d` mit Versionsbyte) liegen nur
  **Abweichungen**: eigene Gläser (IDs ab 1000), geänderte und gelöschte
  Standardgläser. Beim Laden fallen Abweichungen weg, die die Firmware schon
  enthält (gleicher Name und Gewichte auf 0,05 g) oder deren Standardglas es
  nicht mehr gibt; ein geändertes Standardglas ohne Firmware-Eintrag wird ein
  eigenes Glas.
- **Export** erzeugt `glasses_default.h` aus der wirksamen Liste; eigene
  Gläser bekommen neue IDs ab `DEFAULT_NEXT_ID`.

### Leer-Referenz

Die Bestimmung braucht das Gewicht gegen die **leere** Waage, auch nach einer
Tara mit Glas. `scale::Core` merkt sich den Offset der leeren Waage;
`load()` ist das Gewicht, das beim aktuellen Nullpunkt auf der Waage stand,
absolut = `grams + load()`.

- Die erste Tara/Nullung nach dem Start gilt als leer, danach jede mit
  |`load`| ≤ `tolerance` (gleicht Drift aus).
- NegZero, erfolgreiche TareEmpty-Nullung und der Kalibrierschritt
  WaitWeight setzen die Referenz ausdrücklich (`markEmpty`), auch wenn die
  Waage mit Glas gestartet ist.
- Die Referenz liegt mit dem Gedächtnis im RTC-Speicher.

### Glasbestimmung

Im Idle (beide Spielmodi), sobald ein Glas (w > `tolerance`) 500 ms ruhig
steht, und erneut, wenn sich das absolute Gewicht um mehr als `tolerance`
ändert. Gemerkt werden die **letzten 4 Gläser** (`RECENT`), jedes mit
**Referenzgewicht** (beim Aufstellen; nach einer Runde das absolute
Endgewicht) und Zeitpunkt. **Tauschzeit** `glassSwapMin`: Stand ein gemerktes
Glas vor weniger als dieser Zeit auf der Waage, gilt es als direkt
weitergespielt (nichts dazwischen getrunken). Nach dem Deep-Sleep gelten alle
als Pause. Gewicht W absolut, Toleranz `tolerance`, Regeln in dieser
Reihenfolge:

| #   | Bedingung                                                                                                                                                                                                                   | Ergebnis                                                                                                           |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 0   | Glas im Web festgelegt                                                                                                                                                                                                      | dieses Glas                                                                                                        |
| 1   | ein gemerktes Glas mit W ≤ Referenz + Toleranz und W ≥ Leergewicht − Toleranz, innerhalb der Tauschzeit zusätzlich W ≥ Referenz − Toleranz; ältere Gläser nur, wenn das letzte nicht als nachgefüllt gilt (Inhalt 70–115 %) | dasselbe Glas (nächste Referenz)                                                                                   |
| 2   | \|W − Leergewicht\| ≤ Toleranz für ein Glas                                                                                                                                                                                 | leeres Glas (nächstes), Hinweis mit Namen im Prozent-Modus                                                         |
| 3   | Inhalt in 70–115 % der Nennfüllung (`FILL_MIN_PCT`, `FILL_MAX_PCT`)                                                                                                                                                         | kleinste Abweichung von der Nennfüllung; das letzte Glas bleibt bis 10 Prozentpunkte (`LAST_BONUS_PCT`) schlechter |
| 3b  | kein Kandidat, letztes Glas hätte > Toleranz und ≤ 115 % Inhalt                                                                                                                                                             | letztes Glas (leer erkannt, dann wenig eingeschenkt)                                                               |
| 3c  | sonst genau ein Glas mit > Toleranz und ≤ 115 % Inhalt (alle anderen leer schon zu schwer oder überlaufend)                                                                                                                 | dieses Glas                                                                                                        |
| 4   | sonst                                                                                                                                                                                                                       | unbekannt, Gedächtnis bleibt                                                                                       |

Ohne Leer-Referenz oder Liste: unbekannt. Liste oder Festlegung geändert: das
stehende Glas wird neu bestimmt. Gedächtnis und Festlegung überleben den
Deep-Sleep (RTC), nicht den Neustart. Ein festgelegtes Glas, das gelöscht
wird, schaltet zurück auf automatisch.

Grenzen (auflösen durch leeres Auflegen oder Festlegen):

- nach einer Pause ein leichteres, anderes Glas: gilt als dasselbe Glas
  (dazwischen getrunken);
- innerhalb der Tauschzeit außerhalb der Waage getrunken und das Gewicht passt
  zu einem anderen vollen Glas: gilt als das andere Glas;
- ein nie voll gesehenes, halb volles Glas, das wie ein anderes volles wiegt;
  ein Glas, das nicht in der Liste steht.

## Duell (Protokoll v3)

Mehrere Waagen spielen per **ESP-NOW-Broadcast** auf Kanal 1 (kein Pairing).
Voraussetzung: Duell-Modus (Funk läuft dort immer). Jede Waage kennt die
komplette Rundentabelle und berechnet das Ranking selbst; es gibt keinen
Master. Die Logik liegt in `duell_core` und wird auf dem PC mit mehreren simulierten Waagen
und 30 % Paketverlust getestet.

> Bei Protokolländerungen wird `duell::MAGIC` (aktuell `0xD3`) erhöht. Alte und
> neue Firmware ignorieren sich dann; **alle Waagen zusammen flashen**.

### Nachricht

Eine einzige Nachricht, gesendet alle 1 s (`HEARTBEAT_IDLE_MS`), in einer Runde
alle 250 ms (`HEARTBEAT_ACTIVE_MS`) und sofort bei jeder Änderung:

```
magic u8 | phase u8 (Idle/Ready/InRound) | goal f32 | roundId u16 (0 = keine)
| elapsedDs u16 (Zehntelsek. seit Rundenstart) | target f32 | n u8
| n × { mac[6] | status u8 (Pending/Forfeit/Done) | result f32 | durationCs u16 }
```

Little Endian, Kopf 15 Byte, Eintrag 13 Byte, max. 11 Teilnehmer → 158 Byte.

### Ablauf

1. Glas aufgestellt (Ready) → Waage meldet `Ready`, Anzeige „Warte...“ /
   „2/3 bereit“.
2. **Start:** Die Waage mit der höchsten MAC unter allen aktiven Waagen startet,
   wenn **alle** 1,5 s lang (`READY_GRACE_MS`) `Ready` sind; die Karenz beginnt
   neu, wenn eine Waage dazukommt oder wegfällt. Erst 5 s nach Funkstart
   (`STARTUP_GUARD_MS`) darf eine Waage starten. Teilnehmer nach MAC sortiert,
   Ziel aus ihren Zielen gewürfelt.
3. **Beitritt:** jede Nachricht eines Teilnehmers reicht, solange die Runde
   < 10 s (`JOIN_WINDOW_MS`) alt und der eigene Eintrag `Pending` ist.
4. **Ergebnis:** die Waage setzt ihren Eintrag auf `Done` (Gramm, Zeit).
   Tabellen werden monoton gemerged (`Pending < Forfeit < Done`); den eigenen
   Eintrag ändert nur die Waage selbst.
5. **Ranking** lokal: Abstand zum Ziel in 0,01 g, bei Gleichstand die kürzere
   Zeit, sonst geteilter Platz (1, 1, 3). Forfeit = kein Platz. **Final**,
   sobald niemand mehr `Pending` ist.

### Anzeige

| Situation                             | Anzeige                                                   |
| ------------------------------------- | --------------------------------------------------------- |
| Warten auf Start                      | „Warte...“ / „2/3 bereit“                                 |
| Rundenstart                           | Duell-Ziel                                                |
| eigenes Ergebnis, andere trinken noch | Gramm (0,01 g) / „~2. Platz“, im Wechsel mit „2/3 fertig“ |
| final                                 | Gramm / „2. Platz!“, im Wechsel mit der Zeit              |
| aufgegeben                            | „Zu spät!“                                                |
| stiller Wechsel auf Solo              | Hinweis „Solo!“                                           |

Wird der Funk nach dem Final ausgeschaltet (Moduswechsel), bleibt der letzte
finale Rang stehen.

### Ausstieg

Tara (links tippen), Moduswechsel, Fehlstart und Deep-Sleep verlassen eine Runde. Vor dem
Ausschalten wird die Abmeldung dreimal im Abstand von 25 ms gesendet
(`duell_flush_burst`), damit die anderen Waagen sofort Bescheid wissen statt
erst nach 30 s.

### Robustheit

| Mechanismus                                                         | Wert                                                  |
| ------------------------------------------------------------------- | ----------------------------------------------------- |
| Peer gilt als aktiv                                                 | letzte Nachricht < 5 s                                |
| Peer wird vergessen                                                 | keine Nachricht > 10 s                                |
| Forfeit: Teilnehmer verlässt die Runde (Taste, Moduswechsel, Sleep) | sofort                                                |
| Forfeit: Teilnehmer nachweislich in keiner/anderer Runde            | sofort                                                |
| Forfeit: Beitritt verpasst (weiter `Ready`)                         | nach 15 s                                             |
| Forfeit: Teilnehmer nicht mehr gehört                               | 30 s                                                  |
| Harter Rundentimeout (alle `Pending` → Forfeit)                     | 180 s                                                 |
| Nachlauf: verlassene Runde wird weiter gesendet                     | 20 s                                                  |
| WaitReady: Gegner weg oder 60 s ohne Start                          | Solo                                                  |
| WaitReady: Glas 300 ms abgehoben                                    | Solo, direkt Trinken (kürzeres Anheben ändert nichts) |
| Runde vor dem Final verloren                                        | Solo gegen das Duell-Ziel                             |

Eine Waage, die nicht bereit ist (z. B. weil sie noch ein gutes Ergebnis zeigt),
hält den Start auf, bis jemand drückt oder die 60 s ablaufen. Das ist gewollt.

Der Empfang legt Pakete nur in eine Queue (32 Pakete); verarbeitet wird
ausschließlich im Loop. Läuft der Funk außerhalb des Duell-Modus (nur für den
AP), wird die Queue jede Loop geleert und die Waage sendet nichts; so erzeugen
nach dem Wechsel in den Duell-Modus keine alten Pakete Geister-Gegner.

## Tasten

Polling im Loop, kein Interrupt (`keys_core`, `keys::Pad`). Entprellung 30 ms
(`DEBOUNCE_MS`), Drücke unter 50 ms (`MIN_PRESS_MS`) zählen nicht. Jede Flanke
zählt als Aktivität für den Deep-Sleep. Der Druck, der die Waage aufweckt, löst
nichts aus (je Taste, bis sie losgelassen wurde).

Die TTP223-Module laufen im Direktmodus (Lötbrücken A/B offen): Ausgang high,
solange der Finger auf der Fläche liegt.

Ereignisse je Taste: **Tippen** (Loslassen vor der Haltezeit), **Halten**
(sofort bei Erreichen von `holdMs`, Standard 600 ms) und im Ziel-Editor
**Wiederholen** (erst nach 300 ms, dann alle 100 ms). Liegen beide Tasten,
bevor eine davon „Halten“ erreicht hat, liefern sie nur noch das Akkord-Ereignis
**Beide** (nach 2 s, `BOTH_MS`); Einzelereignisse entfallen bis zum Loslassen
beider. Nach einer Aktion, die den Zustand wechselt (Menü auf, Editor auf),
unterdrückt `suppress()` den Rest des laufenden Drucks.

Ab 150 ms (`OVERLAY_MS`) zeigt das Display einen Balken bis zur Haltezeit
(bzw. 2 s bei beiden) mit dem Text der Aktion: „Ziel ändern“, „Menü“,
„Schließen“, „Ausschalten“. Ton: Klick (8 ms) bei jeder Berührung, Ton (30 ms)
beim Halten (beides `SND_KEYS`).

### Bedienzustände (`menu_core`)

| Zustand     | Links tippen                                    | Rechts tippen  | Links halten                 | Rechts halten      | Ende                                          |
| ----------- | ----------------------------------------------- | -------------- | ---------------------------- | ------------------ | --------------------------------------------- |
| Spiel       | Reset + Tara (bricht auch eine Kalibrierung ab) | Info           | Ziel-Editor (nur Game/Duell) | Menü               | –                                             |
| Info        | zurück                                          | nächste Seite  | Ziel-Editor                  | Menü               | 5 s (`INFO_MS`)                               |
| Menü        | Punkt ändern                                    | nächster Punkt | schließen                    | –                  | 10 s (`MENU_MS`)                              |
| Ziel-Editor | −                                               | +              | −, dann wiederholt           | +, dann wiederholt | 2 s ohne Taste: übernehmen (`EDIT_COMMIT_MS`) |

Beide 2 s halten schaltet in jedem Zustand aus: Bildschirm „Aus / Tasten
loslassen“, Deep-Sleep erst nach dem Loslassen (sonst weckt der Finger sofort).

**Infoseiten:** Bester Treffer, Schnellste, Runden, Stufen, Letzte Runden (nur
mit Verlauf), Akku (Prozent, Spannung, Ladezustand), WLAN (nur bei laufendem
AP: Name).

Info, Menü und Ziel-Editor öffnen sich nur in Ruhe (kein Glas, keine Runde);
beginnt eine Runde, schließen sie sich. Tara geht immer.

**Ziel-Editor:** Gramm-Ziel in 1-g-Schritten, Prozent-Ziel in 1-%-Schritten;
nach 10 Wiederholungen (`FAST_AFTER`) in 10-g- bzw. 5-%-Schritten. Grenzen wie
im Web (`goal` 1–5000 g und ≥ `tolerance` + 1, `goalPct` 1–100). Übernommen wird
mit `CH_GOAL` wie aus dem Web (eine laufende Runde behält ihr Ziel).

**Menüpunkte:** Modus, Ziel (öffnet den Editor), Ziel in (Gramm/Prozent),
Zufall, Klassik, Glas (automatisch → Gläser der Liste → automatisch), WLAN
(AP an/aus), Ton (aus/leise/laut), Licht (0, 20, …, 100 %), Info (Version,
Akku), Ausschalten. Jede Änderung wird sofort gespeichert und wirkt wie dieselbe
Änderung aus dem Web.

### Klassik

Klassik = Game-Modus, Ziel `GOAL_DEFAULT` (100 g) in Gramm, Zufall aus
(`cfg::classic`, danach `sanitize`, z. B. bei Toleranz ≥ 99 g). Menüpunkt
Klassik, links tippen (`cfg::classicAction`):

| Zustand                           | Aktion                                             | Hinweis                |
| --------------------------------- | -------------------------------------------------- | ---------------------- |
| nicht Klassik                     | Zustand merken (`ClassicBackup`), dann Klassik     | „Klassik“, Punkt Game  |
| Klassik, gemerkter Zustand gültig | gemerkten Zustand wiederherstellen, Merker löschen | Name des Modus, Punkte |
| Klassik, nichts gemerkt           | nichts                                             | „Klassik“, Punkt Game  |

Gemerkt werden `scaleMode`, `goal`, `goalPercent`, `randomModeEnabled` und
`randomMin` (das `sanitize` am Klassik-Ziel klemmen kann). Jede andere
Änderung mit `CH_MODE`, `CH_GOAL` oder `CH_RANDOM` (Gerät oder Web) löscht den
Merker; nur der Klassik-Wechsel selbst behält ihn (`applyConfig(...,
classicToggle)`). Klassik wirkt wie ein Moduswechsel: Reset mit Tara, auch wenn
der Modus gleich bleibt; eine Duell-Runde wird verlassen. Ein Werksreset
löscht den Merker.

### Modi und Funk

| Modus    | Spiel | Funk (ESP-NOW)      | Statusleiste |
| -------- | ----- | ------------------- | ------------ |
| Game     | solo  | aus (an nur mit AP) | Akku         |
| Duell    | Duell | immer an            | `Vs n`, Akku |
| Standard | Waage | aus (an nur mit AP) | Akku         |

Der Funk läuft genau dann, wenn der Duell-Modus aktiv ist oder der AP läuft
(`syncRadio` in `app.cpp`). AP aus schaltet im Duell-Modus nur den AP ab.
Außerhalb des Duell-Modus nimmt die Waage auch bei laufendem Funk nicht am
Duell teil und ist für andere unsichtbar.

## Anzeige

- OLED im CP437-Modus; `text_core` wandelt UTF-8 für ä ö ü Ä Ö Ü ß. Andere
  Zeichen ohne CP437-Entsprechung (z. B. „…“) sind nicht erlaubt, Texte nutzen
  „...“.
- `ui_model` baut pro Loop ein Bild; Ebenen in dieser Reihenfolge:
  Ausschalten > Haltebalken > Menü/Ziel-Editor > Systembildschirm (Update, Kalibrierung, Sensorfehler) >
  Infoseite > Hinweis (Toast, 1,5 s) > Spiel.
- `ui` zeichnet nur, wenn sich das Bild ändert, höchstens alle 50 ms.
- „Bereit?“ erscheint 400 ms, dann ein Trinkspruch (gespeichert pro Runde).
- Duell-Start: Countdown `3`, `2`, `1` (je 1 s, `COUNTDOWN_STEP_MS`), `Los!`
  (1 s, `GO_SHOW_MS`), dann das Ziel. Fehlstart zeigt `Fehlstart!`.
  Ergebnisse wechseln alle 3 s zwischen Wert und Zeit. Ladeanimation mit 300 ms
  pro Schritt.

| Symbol              | Bedingung                                      |
| ------------------- | ---------------------------------------------- |
| Zufall (oben links) | Zufallsziel aktiv                              |
| WLAN-Bogen          | Config-AP läuft                                |
| `Vs n`              | Duell-Modus, n andere Waagen sichtbar (auch 0) |
| Akku mit Prozent    | Akku angeschlossen (ganz rechts)               |
| Akku mit `!`        | Akku-Warnung (statt der Füllung)               |

Rechts oben von rechts nach links: Akku, `Vs n`, WLAN-Bogen.

## Statistik

`stats_core` zählt pro Waage (nicht pro Person). Summen und Bestwerte liegen im
NVS (Namespace `stats`, mit Versionsbyte, aktuell 2; Version 1 ohne Prozent
und Glas des besten Treffers wird übernommen, andere Versionen beginnen neu),
der Verlauf der letzten 10 Runden nur im RAM.

| Wert            | Regel                                                                       |
| --------------- | --------------------------------------------------------------------------- |
| Runde           | jedes fertige Ergebnis (solo oder Duell); abgebrochene Runden zählen nicht  |
| Stufen          | getrennt: \|d\| = 0 Perfekt, ≤ 0,10 g Not Bad, ≤ 1,00 g Ganz ok             |
| Bester Treffer  | kleinste \|d\| über alle Ziele, mit Ziel und Zeit (nur strikt besser zählt) |
| Schnellste Zeit | nur Runden mit \|d\| ≤ 10 % des Ziels (nur strikt schneller zählt)          |
| Duell           | finaler Stand mit ≥ 2 Teilnehmern; Sieg = Rang 1 ohne Aufgabe               |

d = getrunken − Ziel (im Duell gegen das Duell-Ziel).

**Erfolg im Ergebnis:** Neuer bester Treffer („Neuer Rekord!“ / „0.03g
daneben“) oder neue schnellste Zeit („Schnellste Zeit!“ / „3.87s“), höchstens
einer pro Runde, Rekord zuerst. Läuft als dritter Zustand im 3-s-Wechsel mit
(Wert → Zeit → Erfolg), im Duell erst, wenn der Rang final ist (nicht bei
Aufgabe). Auch die erste Runde ist ein Rekord.

**Info-Rotation** (`statsRotation`, Standard an): Im Game-Idle (Game- und
Duell-Modus) ohne Glas zeigt die Anzeige nach `statsAfterS` (15 s) die
Statistik-Bildschirme je `statsStepS` (4 s), danach das Ziel für `statsGoalS`
(6 s), dann wieder von vorn, auch vor der ersten Runde:

| Bildschirm     | Inhalt                                                      |
| -------------- | ----------------------------------------------------------- |
| Bester Treffer | „0.03g daneben“, „Ziel 100.0g, 4.21s“ (sonst „noch keiner“) |
| Schnellste     | „3.87s“, „1.00g daneben“ (sonst „noch keine“)               |
| Runden         | „42 Runden“, ggf. „5 Siege, 12 Duelle“                      |
| Stufen         | „Perfekt 3“, „Not Bad 7“, „Ganz ok 15“                      |
| Letzte Runden  | bis zu 4 Abweichungen, neueste zuerst (nur mit Verlauf)     |
| Ziel           | wie immer, mit Statusleiste                                 |

Die Statistik-Bildschirme zeigen keine Statusleiste. Glas, Taste, Tara oder
Reset bringen sofort das Ziel zurück, die Wartezeit beginnt neu. Den Deep-Sleep
hält die Rotation nicht auf.

## Energie

### Deep-Sleep

`power::SleepPolicy`: nach `sleepTimeout` Minuten ohne Aktivität, **in jedem
Zustand** (auch mit stehendem Ergebnis). Aktivität ist jede Tastenflanke und
jede Gewichtsänderung ≥ 2 g (geprüft alle 2 s). Blocker, die den Timer laufend
zurücksetzen (die Weboberfläche läuft nur mit AP und hält die Waage damit wach):

- Config-AP läuft,
- eigene Duell-Runde ist offen (noch nicht final),
- eine Taste gedrückt,
- Kalibrierung läuft,
- AP-Neustart, Reboot oder OTA stehen an.

Reihenfolge beim Einschlafen: Funk aus (Runde verlassen, Abmeldung senden) →
Display aus → LEDs und Buzzer aus → HX711 aus + CLK-Hold → GPIO-Wake-up auf
beide Tasten (high) →
`esp_deep_sleep_start()`.

Nach dem Aufwachen folgt der Funk dem Modus: im Duell-Modus sofort wieder an,
sonst aus. Der AP bleibt aus.

### Laden

`charge_core`: CHRG_IO/STDBY_IO alle 100 ms lesen (ohne internen Pull-up).
Pegel 0/1 = lädt, 1/0 = voll, 0/0 = kein USB (ohne USB fehlt der Pull-up),
1/1 = USB ohne Akku. Ein neuer Zustand gilt nach 1 s (`STABLE_MS`); das Blinken
von CHRG ohne Akku ändert also nichts. Bei jedem Wechsel nach dem ersten
stabilen Wert erscheint „Lädt“ bzw. „Akku voll“ als Hinweis.

Beim Laden ist die Zellspannung erhöht: Das Akkusymbol zeigt einen Blitz statt
des Füllstands und keine Warnung, bei „voll“ ist es ganz gefüllt. Beides auch,
wenn „Akku vorhanden“ aus ist. Das Web liefert den Zustand in `/api/status`
als `charge` (`unknown`, `none`, `charging`, `full`, `nobattery`).

Laden hält den Deep-Sleep nicht auf; der TP4056 lädt auch im Schlaf weiter.

### LEDs und Buzzer

`led_core` bestimmt die Farbe beider WS2812, in dieser Rangfolge:

1. **Spiel** (`LED_GAME`): Duell-Warten schwach blau, Bereit weiß, Trinken blau
   pulsierend (1,6 s, `PULSE_MS`), Ergebnis nach Bewertung (Perfekt grün, Not
   Bad gelbgrün, Ganz ok gelb, Schüchtern/Zu gierig rot), Duell-Ergebnis
   vorläufig schwach blau, final Platz 1 grün, sonst orange, Aufgabe rot,
   Fehlstart rot.
2. **Countdown** (`LED_COUNTDOWN`): 3 und 2 rot, 1 gelb, Los grün.
3. **Laden** (`LED_CHARGE`), nur wenn sonst aus: lädt orange pulsierend, voll
   60 s grün (`FULL_SHOW_MS`).

Helligkeit = `ledLevel` % von `MAX_BRIGHT` (160 von 255). Bei `ledLevel` 0, bei
Akku-Warnung und wenn nichts leuchtet, ist die Versorgung abgeschaltet (LED_EN
low). Die LEDs hängen an VSW (Akku bzw. USB) und brauchen mindestens 3,5 V; die
Akku-Warnung (unter 10 %, etwa 3,6 V) schaltet sie vorher ab.

Töne (`sound_core`, 2,7 kHz = Resonanz des MLT-8530, mittel 2 kHz, tief
1,4 kHz). Lautstärke über das PWM-Tastverhältnis (`soundLevel` 0 aus, 1 leise,
2 laut). Jeder Ton gehört zu einem Bit von `soundMask`:

| Bit           | Töne                                                                               |
| ------------- | ---------------------------------------------------------------------------------- |
| `SND_KEYS`    | Klick bei Berührung, Ton beim Halten                                               |
| `SND_START`   | Bereit; Countdown je Zahl (mittel), Los (hoch, 400 ms)                             |
| `SND_RESULT`  | Perfekt / Platz 1: drei Töne; Not Bad, Ganz ok: ein Ton; sonst und Fehlstart: tief |
| `SND_CHARGE`  | USB eingesteckt (aufsteigend), Akku voll (zwei Töne)                               |
| `SND_LOWBATT` | Akku-Warnung (zwei tiefe Töne, einmal je Warnung)                                  |

### Config-AP

Geht nach `wifiTimeout` Minuten ohne Web-Anfrage aus (Hinweis „AP aus“). Im
Duell-Modus läuft der Funk weiter, sonst geht er mit aus. Ein Zeitstempel,
der nach dem Loop-Zeitpunkt liegt, gilt als frische Aktivität.

## Akku

- Messung mit `analogReadMilliVolts` (Werkskalibrierung des ADC, 11 dB),
  16 Samples, getrimmtes Mittel, alle 5 s. Nach dem Ein- oder Ausschalten des
  Funks wird 1 s nicht gemessen (Spannungseinbruch).
- Akkuspannung = Pin-Spannung × `battDividerRatio`.
- Prozent aus einer Li-Ion-Ruhespannungskurve (3,35 V = 0 %, 4,20 V = 100 %),
  geglättet (EMA 0,2). Die Anzeige fällt erst, wenn zwei Messungen in Folge
  mindestens 2 Punkte tiefer liegen, und steigt erst ab 5 Punkten (Laden).
  0 % und 100 % werden direkt übernommen.
- **Warnung** unter 10 %, aus ab 13 %. Keine Abschaltung in Software (die
  Schutzschaltung übernimmt das).
- **Abgleich** im Admin-Bereich: Spannung mit dem Multimeter an den Akkupolen
  messen und eintragen; der Teiler wird daraus berechnet (Bereich 1–6) und
  gespeichert. „Zurücksetzen“ stellt 2,0 wieder her.
- **Ohne Akku** (`batteryPresent` aus, Admin „Akku vorhanden“): kein ADC-Zugriff,
  kein Akkusymbol und keine Warnung, `battery` im Status ist `null`, Abgleich
  liefert 503. Wirkt sofort ohne Neustart. Deep-Sleep bleibt davon unberührt
  (für Netzbetrieb ggf. „Deep-Sleep 0 = nie“ setzen).

## Funk und AP

| Aktion   | Ablauf                                                                                                |
| -------- | ----------------------------------------------------------------------------------------------------- |
| Funk an  | STA-Modus ohne Verbindung, Modem-Sleep aus, 8,5 dBm, Kanal 1, ESP-NOW                                 |
| AP an    | Funk an + Soft-AP (offen, Kanal 1, max. 4 Clients), DNS-Captive-Portal, mDNS `waage.local`, Webserver |
| AP aus   | Webserver und AP aus; Funk bleibt nur im Duell-Modus                                                  |
| Funk aus | Runde verlassen und Abmeldung senden, dann WiFi aus                                                   |

AP-Neustart (SSID geändert) und Reboot (nach OTA) werden nur vorgemerkt und im
Loop nach der HTTP-Antwort ausgeführt. Nach einem OTA-Reboot startet der AP
einmalig automatisch (Merker im RTC-Speicher), damit die Seite neu laden kann.

## Weboberfläche

### Seiten

| Seite    | Inhalt                                                                                          |
| -------- | ----------------------------------------------------------------------------------------------- |
| `/`      | Live-Status (fragt `/api/status` jede Sekunde ab), Modus, Ziel, Zufall, Rotation                |
| `/login` | Passwort                                                                                        |
| `/admin` | Einstellungen, Akku-Abgleich, Kalibrier-Assistent, Firmware-Update mit Fortschritt, Duell-Debug |

Seiten sind statisch (PROGMEM), Daten kommen per JSON. Formulare senden nur
geänderte Felder.

### Sicherheit

- Anmeldung erzeugt ein 128-bit-Zufallstoken (`esp_random`) als Cookie
  `waage_session` (`HttpOnly; SameSite=Strict`), Vergleich in konstanter Zeit.
  Abmelden oder Passwortwechsel machen es ungültig.
- Login-Bremse: nach 5 Fehlversuchen 30 s gesperrt.
- Der AP ist offen; das Admin-Passwort schützt nur die Einstellungen.

### API

Vollständige Beschreibung mit allen Feldern: Kommentar in `firmware/waage/web.h`.
Anfragen `application/x-www-form-urlencoded`, Antworten JSON mit
`Cache-Control: no-store`, Fehler `{"ok":false,"error":"…","field":"…"}`.

| Route                                                              | Zweck                                                                                                              |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| `GET /api/status`                                                  | Gewicht, Modus, Phase, busy, Ziel, Funk/AP, Akku (Prozent, Spannung, Pin-mV, Teiler, Warnung), Ladestatus `charge` |
| `GET/POST /api/config`                                             | Ziel, Zufall, Rotation, Modus, Info-Rotation (Moduswechsel während Spiel → 409)                                    |
| `GET /api/stats`                                                   | Statistik: Zähler, bester Treffer, schnellste Zeit, Duelle, letzte Runden                                          |
| `GET /api/glasses`, `POST /api/glasses/select`                     | Gläserliste, erkanntes Glas, absolutes Gewicht; Glas festlegen (`id`, 0 = automatisch)                             |
| `POST /api/admin/glasses{,/delete,/restore}`                       | Glas anlegen/ändern, löschen, Standard wiederherstellen (`all=1`: alles)                                           |
| `GET /api/admin/glasses/export`                                    | `glasses_default.h` zum Download                                                                                   |
| `POST /api/admin/stats/reset`                                      | Statistik zurücksetzen                                                                                             |
| `GET/POST /api/admin/config`                                       | SSID, Toleranz, Auto-Reset, Timeouts, Auto-Zero, Passwort                                                          |
| `POST /api/admin/battcal`                                          | `measuredV=<V>` oder `reset=1`                                                                                     |
| `POST /api/admin/cal/{start,measure,cancel}`, `GET /api/admin/cal` | Kalibrier-Assistent                                                                                                |
| `GET /api/admin/update/allowed`, `POST /api/admin/update`          | Firmware-Update                                                                                                    |
| `GET /api/admin/duell`                                             | Duell-Debug (Gegner, Rundentabelle)                                                                                |

### Firmware-Update

Nur außerhalb von Spiel, Runde und Kalibrierung (sonst 409). Ein abgebrochener
Upload ruft `Update.abort()` auf, der nächste Versuch funktioniert ohne
Neustart. Reißt die Verbindung erst nach dem erfolgreichen Abschluss ab, gilt
das Update als gelungen (das neue Image ist bereits aktiv). Nach Erfolg: Antwort senden, Runde verlassen, nach 1 s Neustart, AP
danach wieder an. Während des Uploads blockiert der Loop (10–30 s).

## Build und Version

- Profil `c3` in `firmware/waage/sketch.yaml` mit festen Versionen: ESP32-Core 3.3.12,
  Adafruit SSD1306 2.5.17, Adafruit GFX 1.12.6, Adafruit BusIO 1.17.4,
  HX711 (Rob Tillaart) 0.6.5.
- `firmware/tools/gen_version.sh` schreibt `firmware/waage/version_gen.h` aus `git describe`
  (nicht eingecheckt); ohne die Datei heißt die Version `dev-<Datum>`. Die
  Version erscheint beim Start auf dem Display, im Seriellen Log, im Web und im
  Duell-Debug.
- `firmware/compile.sh` baut im Docker-Image (arduino-cli 1.3.1, per sha256 geprüft);
  das Image-Tag hängt vom Inhalt von `Dockerfile` und `sketch.yaml` ab.
- Partitionstabelle `min_spiffs` (2 × 1,9 MB App für OTA, kein Dateisystem). Flash-Belegung derzeit ca. 66 %.
  Eine Waage mit der Standard-Partitionstabelle (z. B. ein Testaufbau) muss einmal per USB geflasht werden.

## Tests

`./firmware/test/run.sh` baut jeden Test mit `g++ -std=c++17 -Wall -Wextra -Werror` und
führt ihn aus; `SANITIZE=1` zusätzlich mit AddressSanitizer und UBSan.

| Test                                   | Prüft                                                                                |
| -------------------------------------- | ------------------------------------------------------------------------------------ |
| `duell_core_test`, `duell_sim_test`    | Protokoll, Merge, Ranking; 2–4 Waagen mit Paketverlust, Ausstieg                     |
| `config_core_test`                     | Sanitize, Validierung, Parser, altes EEPROM-Abbild bit-genau                         |
| `scale_core_test`                      | Filter, Stabilität, Tara, Nullung, Kalibrierung inkl. Fehlerpfade, Zeitüberlauf      |
| `keys_core_test`, `menu_core_test`     | Prellen, Tippen/Halten/Wiederholen, Akkord, Weck-Druck; Menü, Editor, Zeitlimits     |
| `charge_core_test`, `led_core_test`    | Ladestatus, Entprellung; LED-Farben, Masken, Helligkeit, Tonmuster und Ereignis-Bits |
| `battery_core_test`, `power_core_test` | Kurve, Hysterese, Abgleich; Sleep-Policy, AP-Timeout, Zeitüberlauf                   |
| `text_core_test`                       | CP437, Layout, alle Texte ohne Ersatzzeichen                                         |
| `web_core_test`                        | JSON-Escaping, Cookies, Token, Login-Bremse                                          |
| `game_core_test`, `game_duel_sim_test` | Solo- und Duell-Regeln mit Gewichtsskripten, mehrere Waagen                          |
| `stats_core_test`                      | Stufen, Bestwert, schnellste Zeit, Erfolge, Duell, Verlauf                           |
| `glass_core_test`                      | Namen, Liste, Speichern, Prune, Export, Regeln 0–4, Szenarien am Tisch (Tauschzeit)  |
| `ui_model_test`                        | Ebenen, Symbole, Texte, Erfolg im Ergebnis, Info-Rotation                            |

## Abnahme auf der Hardware

Vor dem Merge mit mindestens zwei Waagen:

- [ ] Erster Start nach dem Flashen: Einstellungen und Kalibrierfaktor übernommen
      (bekanntes Gewicht vorher und nachher wiegen).
- [ ] Kurzdruck mit Glas tariert; Glas weg → nach 1 s Nullung (NegZero).
- [ ] Solo: gutes Ergebnis bleibt beim Abheben, schlechtes verschwindet.
- [ ] Tasten: Tippen/Halten links und rechts, Balken mit Text, Klick und
      Halteton; beide 2 s → aus, Aufwachen erst nach erneutem Tippen.
- [ ] Ziel-Editor: −/+, schnell nach 10 Wiederholungen, Übernahme nach 2 s;
      Menü: alle Punkte, Schließen per Halten und nach 10 s.
- [ ] Haltezeit im Admin ändern (z. B. 0,4 / 1,2 s): Balken folgt sofort, Wert
      bleibt nach Neustart.
- [ ] Ton und Licht: jede Stufe und jedes Ereignis einzeln abschalten (Admin),
      Lautstärke und Helligkeit am Gerät.
- [ ] USB: „Lädt“ + Ton + orange; voll → „Akku voll“, 60 s grün.
- [ ] Duell-Countdown auf zwei Rev.-2-Waagen synchron genug; Fehlstart vor
      `Los!` → „Fehlstart!“, Gegner sieht „aufgegeben“; Duell mit einer
      v1-Waage (v1.6.1).
- [ ] Klassik: aus Duell mit Prozent/Zufall → Game 100 g; Menü zeigt dann
      „Zurück“; zurück nach Deep-Sleep stellt alles wieder her; nach einer
      Änderung im Web wieder „Klassik“.
- [ ] Umlaute auf dem Display („Schüchtern“, Trinksprüche).
- [ ] Deep-Sleep aus stehendem Ergebnis; Schlafstrom (HX711 aus); Aufwachen im
      Duell-Modus mit Funk an, im Game-Modus ohne.
- [ ] HX711 abgezogen → „Sensorfehler“, wieder angesteckt → Waage läuft.
- [ ] Akku: Multimeter gegen `/api/status` vor und nach dem Abgleich; Warnsymbol
      bei < 10 %.
- [ ] OTA: Erfolg, Abbruch mit erneutem Versuch, 409 während einer Runde.
- [ ] SSID im Admin ändern → AP startet neu, Seite unter neuem Namen erreichbar.
- [ ] Duell mit 2–3 Waagen: Start, vorläufiger und finaler Rang auf allen gleich;
      gut bleibt / schlecht geht nach Final + 3 s.
- [ ] Duell: Moduswechsel mitten in der Runde → andere Waage sieht sofort
      „aufgegeben“.
- [ ] Game-Modus mit AP an: Waage taucht bei anderen nicht als Gegner auf.
- [ ] Duell-Modus: AP aus → `Vs n` bleibt, Duell läuft weiter.
- [ ] Gläser: echte Leergewichte wiegen und eintragen; Krug voll → erkannt,
      Runde, halb leer wieder aufgestellt → weiter Krug; leeres Glas auflegen →
      Name; Prozent-Runde mit Ergebnis in Prozent und Gramm; Tara mit Glas,
      Glas weg und wieder hin → gleiches Glas; nach Deep-Sleep noch bekannt.
- [ ] Gläser im Admin anlegen, exportieren, ins Repo, flashen → kein doppelter
      Eintrag.
- [ ] Statistik: „Neuer Rekord!“ im Ergebnis-Wechsel; nach 15 s ohne Glas
      Statistik je 4 s, Ziel 6 s, Zeiten im Admin änderbar; Glas/Taster
      bringt sofort das Ziel; Werte nach
      Deep-Sleep noch da, Verlauf leer; Zurücksetzen im Admin.
