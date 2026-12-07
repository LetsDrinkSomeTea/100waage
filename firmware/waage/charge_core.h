#pragma once
#include <stdint.h>

// ── Ladestatus TP4056 (rein, ohne Arduino) ────────────────────────────────────
// CHRG und STDBY sind Open-Drain (aktiv low), auf der Platine an +5V (USB)
// hochgezogen und auf ~3,2 V geteilt. Ohne USB fehlt der Pull-up, beide Pins
// lesen low. Pegel (CHRG_IO/STDBY_IO): 0/1 laedt, 1/0 voll, 0/0 kein USB,
// 1/1 USB ohne Akku (bzw. Fehler).

namespace charge {

enum class State : uint8_t {
  Unknown, // noch kein stabiler Wert
  NoUsb,
  Charging,
  Full,
  NoBattery
};

// Pegel der beiden Pins (true = high)
State decode(bool chrgHigh, bool stdbyHigh);

// Ein neuer Zustand gilt erst, wenn er so lange ununterbrochen anliegt. Ohne
// Akku blinkt CHRG; der Zustand bleibt dann beim letzten stabilen Wert.
constexpr uint32_t STABLE_MS = 1000;

class Filter {
public:
  void reset(uint32_t now);
  // Rohzustand pollen; liefert den gefilterten Zustand
  State update(State raw, uint32_t now);
  State state() const { return state_; }
  uint32_t since() const { return stateSince_; } // seit wann state() gilt
  // true einmal nach jedem Wechsel des gefilterten Zustands (nicht beim ersten
  // stabilen Wert nach reset())
  bool takeChanged();

private:
  State state_ = State::Unknown, raw_ = State::Unknown;
  uint32_t rawSince_ = 0, stateSince_ = 0;
  bool changed_ = false;
};

// USB steckt (Laden, voll oder ohne Akku)
inline bool usb(State s) {
  return s == State::Charging || s == State::Full || s == State::NoBattery;
}

// Hinweis beim Wechsel (UTF-8) oder nullptr: "Lädt", "Akku voll"
const char *toastText(State s);

// Kurzname fuer das Web: "unknown", "none", "charging", "full", "nobattery"
const char *key(State s);

} // namespace charge
