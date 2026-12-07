#pragma once
#include <stdint.h>

// ── Zwei Tasten (rein, ohne Arduino) ──────────────────────────────────────────
// Links (L) und rechts (R), je HIGH = beruehrt. Wird in jedem Loop mit den
// rohen Pegeln gepollt. Entprellung: ein Pegel gilt erst, wenn er DEBOUNCE_MS
// stabil anliegt. Ereignisse:
//   Short   Loslassen vor holdMs
//   Hold    holdMs erreicht (sofort, nicht erst beim Loslassen)
//   Repeat  danach alle REPEAT_MS, solange gehalten (z. B. Ziel schnell
//   aendern) Both    beide Tasten BOTH_MS zusammen gehalten
// Sobald beide gleichzeitig unten sind (bevor eine ihr Hold ausgeloest hat),
// liefern sie bis zum Loslassen beider nur noch Both.

namespace keys {

constexpr uint32_t DEBOUNCE_MS = 30;
constexpr uint32_t MIN_PRESS_MS = 50; // kuerzere Beruehrungen loesen nichts aus
constexpr uint32_t OVERLAY_MS = 150;  // ab hier zeigt das Display den Balken
constexpr uint32_t BOTH_MS = 2000;
constexpr uint32_t REPEAT_DELAY_MS = 300; // nach Hold bis zum ersten Repeat
constexpr uint32_t REPEAT_MS = 100;
constexpr uint32_t DEFAULT_HOLD_MS = 600;

enum class Ev : uint8_t {
  None,
  ShortL,
  ShortR,
  HoldL,
  HoldR,
  RepeatL,
  RepeatR,
  Both
};

// Fortschritt fuer den Haltebalken
enum class Holding : uint8_t { None, L, R, Both };
struct Progress {
  Holding what;
  uint32_t heldMs, targetMs; // Balken voll bei targetMs
};

class Pad {
public:
  // Beim Boot gehaltene Tasten (Weck-Beruehrung) bis zum Loslassen ignorieren
  void begin(bool lAtBoot, bool rAtBoot, uint32_t now);
  void setHoldMs(uint32_t ms) { holdMs_ = ms; }
  uint32_t holdMs() const { return holdMs_; }

  // Hoechstens ein Ereignis pro Aufruf
  Ev update(bool l, bool r, uint32_t now);

  // Laufende Beruehrungen bis zum Loslassen ignorieren (z. B. nachdem ein Hold
  // in einen anderen Bildschirm gewechselt hat)
  void suppress();

  bool anyDown() const { return l_.down || r_.down; } // entprellt
  bool takeEdge();  // true einmal nach jeder entprellten Flanke (Aktivitaet)
  bool takePress(); // true einmal nach jedem neuen Beruehren (Klick)
  Progress progress(uint32_t now) const;

private:
  struct Key {
    bool raw = false, down = false, ignore = false, held = false;
    uint32_t rawSince = 0, since = 0, lastRep = 0;
  };
  // entprellt; true bei Flanke
  bool debounce(Key &k, bool level, uint32_t now);
  Ev single(Key &k, bool released, Ev shortEv, Ev holdEv, Ev repEv,
            uint32_t now);

  Key l_, r_;
  bool chord_ = false, bothFired_ = false;
  uint32_t chordSince_ = 0;
  bool edge_ = false, press_ = false;
  uint32_t holdMs_ = DEFAULT_HOLD_MS;
};

} // namespace keys
