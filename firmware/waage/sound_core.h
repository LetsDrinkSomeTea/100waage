#pragma once
#include <stdint.h>

// ── Toene fuer den passiven Buzzer (rein, ohne Arduino) ───────────────────────
// Ein Muster ist eine Folge von Schritten (Frequenz, Dauer); Frequenz 0 =
// Pause. Der Player sagt pro Loop, welche Frequenz gerade klingen soll. Jedes
// Muster gehoert zu einem Ereignis-Bit der Config (cfg::SND_*).

namespace sound {

constexpr uint16_t F_HIGH = 2700; // Resonanz MLT-8530 (am lautesten)
constexpr uint16_t F_MID = 2000;
constexpr uint16_t F_LOW = 1400;
constexpr int MAX_STEPS = 6;

struct Step {
  uint16_t hz;
  uint16_t ms;
};

struct Pattern {
  uint8_t n;
  Step s[MAX_STEPS];
};

enum class Cue : uint8_t {
  Click,      // Taste beruehrt
  Hold,       // Haltezeit erreicht
  Ready,      // "Bereit?" (solo)
  Count,      // Countdown 3, 2, 1
  Go,         // "Los!"
  Good,       // Perfekt / Duell gewonnen
  Ok,         // brauchbares Ergebnis
  Bad,        // daneben, Duell verloren, Fehlstart
  ChargeIn,   // USB eingesteckt, laedt
  ChargeFull, // Akku voll
  LowBatt     // Akku schwach
};

const Pattern &pattern(Cue c);
// Ereignis-Bit (cfg::SND_*) des Musters
uint8_t eventBit(Cue c);

class Player {
public:
  // Startet ein Muster (unterbricht ein laufendes)
  void play(Cue c, uint32_t now);
  // Frequenz, die jetzt klingen soll (0 = still)
  uint16_t update(uint32_t now);
  bool busy() const { return active_; }

private:
  const Pattern *p_ = nullptr;
  uint8_t step_ = 0;
  uint32_t stepSince_ = 0;
  bool active_ = false;
};

} // namespace sound
