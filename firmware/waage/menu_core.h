#pragma once
#include "config_core.h"
#include "keys_core.h"
#include <stddef.h>
#include <stdint.h>

// ── Bedienung mit zwei Tasten (rein, ohne Arduino) ────────────────────────────
// Feste Rollen: L = Tara / Zurueck / Minus, R = Weiter / Menue / Plus.
//
// Spiel:   L kurz Tara · R kurz Info-Seiten · L halten Ziel aendern ·
//          R halten Menue · beide 2 s Ausschalten (ueberall)
// Info:    R kurz naechste Seite (nach der letzten zurueck) · L kurz zurueck ·
//          nach INFO_MS zurueck
// Menue:   R kurz naechster Punkt · L kurz Wert aendern · L halten oder
//          MENU_MS ohne Tippen schliessen
// Ziel:    L −, R + (halten = schnell); EDIT_COMMIT_MS nach dem letzten
//          Tippen uebernommen, zurueck dorthin, woher man kam
//
// Info, Menue und Ziel gibt es nur, wenn ctx.idle (Ruhe oder Ergebnis).

namespace menu {

constexpr uint32_t INFO_MS = 5000;
constexpr uint32_t MENU_MS = 10000;
constexpr uint32_t EDIT_COMMIT_MS = 2000;
constexpr int FAST_AFTER = 10; // so viele Wiederholungen, dann grosse Schritte

enum class State : uint8_t { Game, Info, Menu, GoalEdit };

enum class Item : uint8_t {
  Mode,
  Goal,
  GoalUnit, // Gramm / Prozent
  Random,
  Classic,
  Glass,
  Wifi,
  Sound,
  Light,
  Info,
  PowerOff
};
constexpr int ITEM_COUNT = 11;

enum class Page : uint8_t {
  Best,
  Fastest,
  Rounds,
  Levels,
  Recent, // nur mit Verlauf
  Battery,
  Wifi // nur mit AP
};

enum class Act : uint8_t {
  None,
  Tare,
  NextMode,
  SetGoal, // value: g bzw. %
  ToggleGoalUnit,
  ToggleRandom,
  Classic,
  NextGlass,
  ToggleWifi,
  SetSound, // value: 0..2
  SetLight, // value: 0..100
  PowerOff
};

struct Action {
  Act act;
  float value;
  bool suppress; // laufende Beruehrung bis zum Loslassen ignorieren
};

// Was die App gerade weiss (pro Aufruf)
struct Ctx {
  bool idle;    // Ruhe oder Ergebnis (kein Countdown, kein Trinken, ...)
  bool canPlay; // Game- oder Duell-Modus (Ziel ist sinnvoll)
  bool percent; // Ziel in Prozent
  float goal;   // aktuelles Ziel [g] bzw. [%]
  float goalMin, goalMax;
  bool hasRecent; // Statistik mit "Letzte Runden"
  bool apOn;
  uint8_t soundLevel; // 0..2
  uint8_t ledLevel;   // 0..100
};

class Controller {
public:
  Action onKey(keys::Ev e, const Ctx &c, uint32_t now);
  // Zeitablaeufe; liefert SetGoal, wenn der Ziel-Editor uebernimmt
  Action tick(const Ctx &c, uint32_t now);
  void close(); // zurueck ins Spiel (z. B. Kalibrierung, OTA)

  State state() const { return state_; }
  Item item() const { return item_; }
  Page page() const { return page_; }
  float editValue() const { return edit_; }

private:
  void enterEdit(const Ctx &c, State back, uint32_t now);
  bool nextPage(const Ctx &c); // false: keine weitere Seite
  Action itemAction(const Ctx &c, uint32_t now);
  void step(const Ctx &c, int dir, bool repeat);

  State state_ = State::Game, back_ = State::Game;
  Item item_ = Item::Mode;
  Page page_ = Page::Best;
  float edit_ = 0.0f;
  int repeats_ = 0;
  uint32_t last_ = 0; // letzte Taste (Timeouts)
};

// Naechste Lautstaerke bzw. Helligkeit im Menue
uint8_t nextSound(uint8_t level);
uint8_t nextLight(uint8_t level); // 0, 20, 40, 60, 80, 100, 0, ...

// Anzeigetexte (UTF-8)
const char *itemTitle(Item i);
const char *soundName(uint8_t level); // "aus", "leise", "laut"

} // namespace menu
