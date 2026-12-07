#pragma once
#include "charge_core.h"
#include "config_core.h"
#include "game_core.h"
#include <stdint.h>

// ── WS2812 in der Waagschale (rein, ohne Arduino) ─────────────────────────────
// Zwei LEDs leuchten durch die Fenster der Schale. Was leuchtet, waehlt die
// Config (cfg::LED_*); Vorrang: Spiel > Countdown > Laden. Sonst aus
// (Versorgung abgeschaltet, spart Strom). Bei Akku-Warnung immer aus.

namespace led {

constexpr int COUNT = 2;
constexpr uint8_t MAX_BRIGHT = 160; // bei 100 %: Strom und Blendung begrenzen
constexpr uint32_t PULSE_MS = 1600; // Pulsieren (Trinken, Laden)
constexpr uint32_t FULL_SHOW_MS = 60000; // "voll" so lange gruen

struct Rgb {
  uint8_t r, g, b;
};

struct Frame {
  bool on; // false: Versorgung aus (LED_EN high)
  Rgb c[COUNT];
};

bool same(const Frame &a, const Frame &b);

struct Input {
  const game::View *view;
  bool lowBatt;
  uint8_t mask;  // cfg::LED_*
  uint8_t level; // 0..100 %
  charge::State charge;
  uint32_t chargeSince; // seit wann der Ladezustand gilt
  uint32_t now;
};

Frame compute(const Input &in);

} // namespace led
