// Unit-Tests fuer die LED-Farben und die Buzzer-Muster.
#include "check.h"
#include "led_core.h"
#include "sound_core.h"

using namespace led;

static game::View view(game::Screen s) {
  game::View v = {};
  v.screen = s;
  v.countdown = -1;
  return v;
}

static Input input(const game::View &v, uint32_t now = 0) {
  Input in = {};
  in.view = &v;
  in.mask = cfg::LED_ALL;
  in.level = 100;
  in.charge = charge::State::NoUsb;
  in.now = now;
  return in;
}

// beide LEDs gleich; Kanalverhaeltnis r:g:b
static bool both(const Frame &f) {
  return f.on && f.c[0].r == f.c[1].r && f.c[0].g == f.c[1].g &&
         f.c[0].b == f.c[1].b;
}
static bool green(const Frame &f) {
  return both(f) && f.c[0].g == MAX_BRIGHT && f.c[0].r == 0 && f.c[0].b == 0;
}
static bool red(const Frame &f) {
  return both(f) && f.c[0].r == MAX_BRIGHT && f.c[0].g == 0 && f.c[0].b == 0;
}

static void testGame() {
  CHECK(!compute(input(view(game::Screen::IdleGame))).on);
  CHECK(!compute(input(view(game::Screen::IdleStandard))).on);
  CHECK(!compute(input(view(game::Screen::Taring))).on);

  game::View v = view(game::Screen::ResultSolo);
  v.rating = game::Rating::Perfect;
  CHECK(green(compute(input(v))));
  v.rating = game::Rating::Greedy;
  CHECK(red(compute(input(v))));
  // Akku schwach, Helligkeit 0 oder Spiel abgewaehlt: aus
  Input in = input(v);
  in.lowBatt = true;
  CHECK(!compute(in).on);
  in = input(v);
  in.level = 0;
  CHECK(!compute(in).on);
  in = input(v);
  in.mask = cfg::LED_COUNTDOWN | cfg::LED_CHARGE;
  CHECK(!compute(in).on);
  // Helligkeit skaliert
  in = input(v);
  in.level = 50;
  CHECK(compute(in).c[0].r == MAX_BRIGHT / 2);

  v = view(game::Screen::ResultDuel);
  v.isFinal = true;
  v.rank = 1;
  CHECK(green(compute(input(v))));
  v.forfeit = true;
  CHECK(red(compute(input(v))));
  CHECK(red(compute(input(view(game::Screen::FalseStart)))));

  // Trinken pulsiert
  v = view(game::Screen::Drinking);
  uint8_t lo = compute(input(v, 0)).c[0].b;
  uint8_t hi = compute(input(v, PULSE_MS / 2)).c[0].b;
  CHECK(lo < hi && hi == MAX_BRIGHT);
}

static void testCountdown() {
  game::View v = view(game::Screen::DuelStart);
  v.countdown = 3;
  CHECK(red(compute(input(v))));
  v.countdown = 1;
  Frame f = compute(input(v));
  CHECK(f.on && f.c[0].r == MAX_BRIGHT && f.c[0].g > 0);
  v.countdown = 0;
  CHECK(green(compute(input(v))));
  // Countdown abgewaehlt: waehrend 3-2-1 aus, nach "Los" Spielfarbe
  Input in = input(v);
  in.mask = cfg::LED_GAME;
  v.countdown = 2;
  CHECK(!compute(in).on);
  v.countdown = -1;
  CHECK(green(compute(in)));
}

static void testCharge() {
  game::View v = view(game::Screen::IdleGame);
  Input in = input(v, 1000);
  in.charge = charge::State::Charging;
  in.chargeSince = 1000;
  Frame f = compute(in);
  CHECK(f.on && f.c[0].r > 0 && f.c[0].b == 0);
  in.charge = charge::State::Full;
  CHECK(green(compute(in)));
  in.now = 1000 + FULL_SHOW_MS;
  CHECK(!compute(in).on);
  // Spiel hat Vorrang
  game::View d = view(game::Screen::Drinking);
  in = input(d, PULSE_MS / 2);
  in.charge = charge::State::Charging;
  CHECK(compute(in).c[0].b == MAX_BRIGHT);
  // abgewaehlt
  in = input(v, 0);
  in.charge = charge::State::Charging;
  in.mask = cfg::LED_GAME;
  CHECK(!compute(in).on);
}

static void testSame() {
  game::View v = view(game::Screen::Drinking);
  Frame a = compute(input(v)), b = a;
  CHECK(same(a, b));
  b.c[1].g = 1;
  CHECK(!same(a, b));
  Frame off1 = {}, off2 = {};
  CHECK(same(off1, off2));
}

static void testSound() {
  using namespace sound;
  Player p;
  CHECK(p.update(0) == 0);
  p.play(Cue::Good, 1000);
  CHECK(p.busy());
  CHECK(p.update(1000) == F_HIGH);
  CHECK(p.update(1079) == F_HIGH);
  CHECK(p.update(1080) == 0); // Pause
  CHECK(p.update(1140) == F_HIGH);
  // spaet gepollt: springt in den richtigen Schritt
  CHECK(p.update(1281) == F_HIGH); // dritter Ton ab 1280
  CHECK(p.update(1480) == 0);      // Ende nach 80+60+80+60+200
  CHECK(!p.busy());
  p.play(Cue::Bad, 0xFFFFFFF0u); // ueber den Ueberlauf
  CHECK(p.update(0x10) == F_LOW);
  CHECK(p.update(0xFFFFFFF0u + 300) == 0);
  // neues Muster unterbricht
  p.play(Cue::Good, 0);
  p.play(Cue::Click, 10);
  CHECK(p.update(17) == F_HIGH);
  CHECK(p.update(18) == 0);
  // jedes Muster hat ein Ereignis-Bit und mindestens einen Ton
  for (int c = 0; c <= (int)Cue::LowBatt; c++) {
    CHECK(eventBit((Cue)c) & cfg::SND_ALL);
    CHECK(pattern((Cue)c).n >= 1 && pattern((Cue)c).s[0].hz > 0);
  }
  CHECK(eventBit(Cue::Click) == cfg::SND_KEYS);
  CHECK(eventBit(Cue::Count) == cfg::SND_START);
  CHECK(eventBit(Cue::ChargeFull) == cfg::SND_CHARGE);
}

int main() {
  testGame();
  testCountdown();
  testCharge();
  testSame();
  testSound();
  return finish("led_core_test");
}
