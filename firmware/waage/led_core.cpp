#include "led_core.h"

namespace led {

namespace {

constexpr Rgb OFF = {0, 0, 0};
constexpr Rgb WHITE = {200, 200, 200};
constexpr Rgb BLUE = {0, 40, 255};
constexpr Rgb GREEN = {0, 255, 0};
constexpr Rgb LIME = {120, 255, 0};
constexpr Rgb YELLOW = {255, 170, 0};
constexpr Rgb ORANGE = {255, 80, 0};
constexpr Rgb RED = {255, 0, 0};

bool isOff(Rgb c) { return c.r == 0 && c.g == 0 && c.b == 0; }

// Dreieck 30..100 % ueber PULSE_MS
uint8_t pulse(uint32_t t) {
  const uint32_t p = t % PULSE_MS, half = PULSE_MS / 2;
  const uint32_t x = p < half ? p : PULSE_MS - p; // 0..half
  return (uint8_t)(30 + 70 * x / half);
}

Rgb ratingColor(game::Rating r) {
  switch (r) {
  case game::Rating::Perfect:
    return GREEN;
  case game::Rating::NotBad:
    return LIME;
  case game::Rating::Ok:
    return YELLOW;
  case game::Rating::Shy:
  case game::Rating::Greedy:
    return RED;
  }
  return OFF;
}

// Farbe aus dem Spiel; pct: Pulsieren (100 = ruhig)
Rgb gameColor(const game::View &v, uint32_t now, uint8_t *pct) {
  switch (v.screen) {
  case game::Screen::WaitDuel:
    *pct = 25;
    return BLUE;
  case game::Screen::Ready:
    return WHITE;
  case game::Screen::DuelStart:
    return v.countdown >= 0 ? OFF : GREEN; // Countdown hat eigene Farben
  case game::Screen::Drinking:
    *pct = pulse(now - v.screenSince);
    return BLUE;
  case game::Screen::ResultSolo:
    return ratingColor(v.rating);
  case game::Screen::ResultDuel:
    if (v.forfeit)
      return RED;
    if (!v.isFinal) {
      *pct = 25;
      return BLUE;
    }
    return v.rank == 1 ? GREEN : ORANGE;
  case game::Screen::FalseStart:
    return RED;
  case game::Screen::IdleGame:
  case game::Screen::IdleStandard:
  case game::Screen::Taring:
    break;
  }
  return OFF;
}

Rgb countdownColor(const game::View &v) {
  if (v.screen != game::Screen::DuelStart || v.countdown < 0)
    return OFF;
  if (v.countdown == 0)
    return GREEN;
  return v.countdown == 1 ? YELLOW : RED;
}

Rgb scale(Rgb c, uint32_t level, uint32_t pct) {
  const uint32_t k = (uint32_t)MAX_BRIGHT * level * pct; // / (255*100*100)
  auto f = [k](uint8_t x) {
    uint32_t v = (uint32_t)x * k / (255u * 100u * 100u);
    return (uint8_t)(x && !v ? 1 : v); // nicht ganz verschwinden
  };
  return {f(c.r), f(c.g), f(c.b)};
}

} // namespace

bool same(const Frame &a, const Frame &b) {
  if (a.on != b.on)
    return false;
  for (int i = 0; i < COUNT; i++)
    if (a.c[i].r != b.c[i].r || a.c[i].g != b.c[i].g || a.c[i].b != b.c[i].b)
      return false;
  return true;
}

Frame compute(const Input &in) {
  Frame f = {};
  if (in.lowBatt || in.level == 0 || !in.view)
    return f;
  uint8_t pct = 100;
  Rgb c = OFF;
  if (in.mask & cfg::LED_GAME)
    c = gameColor(*in.view, in.now, &pct);
  if (isOff(c) && (in.mask & cfg::LED_COUNTDOWN)) {
    pct = 100;
    c = countdownColor(*in.view);
  }
  if (isOff(c) && (in.mask & cfg::LED_CHARGE)) {
    const uint32_t t = in.now - in.chargeSince;
    if (in.charge == charge::State::Charging) {
      c = ORANGE;
      pct = pulse(t);
    } else if (in.charge == charge::State::Full && t < FULL_SHOW_MS) {
      c = GREEN;
      pct = 100;
    }
  }
  if (isOff(c))
    return f;
  f.on = true;
  for (int i = 0; i < COUNT; i++)
    f.c[i] = scale(c, in.level, pct);
  return f;
}

} // namespace led
