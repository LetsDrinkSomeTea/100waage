// Unit-Tests fuer den Ladestatus (TP4056 CHRG/STDBY).
#include "charge_core.h"
#include "check.h"
#include <cstring>

using namespace charge;

static void testDecode() {
  CHECK(decode(false, true) == State::Charging);
  CHECK(decode(true, false) == State::Full);
  CHECK(decode(false, false) == State::NoUsb);
  CHECK(decode(true, true) == State::NoBattery);
  CHECK(usb(State::Charging) && usb(State::Full) && usb(State::NoBattery));
  CHECK(!usb(State::NoUsb) && !usb(State::Unknown));
}

static void testFilter() {
  Filter f;
  f.reset(1000);
  CHECK(f.state() == State::Unknown);
  // erster stabiler Wert: kein "Wechsel"
  f.update(State::NoUsb, 1000);
  CHECK(f.update(State::NoUsb, 1000 + STABLE_MS - 1) == State::Unknown);
  CHECK(f.update(State::NoUsb, 1000 + STABLE_MS) == State::NoUsb);
  CHECK(!f.takeChanged());
  // USB an: erst nach STABLE_MS
  f.update(State::Charging, 5000);
  CHECK(f.update(State::Charging, 5000 + STABLE_MS - 1) == State::NoUsb);
  CHECK(f.update(State::Charging, 5000 + STABLE_MS) == State::Charging);
  CHECK(f.takeChanged());
  CHECK(!f.takeChanged());
  // Blinken (ohne Akku) aendert nichts
  for (uint32_t t = 8000; t < 20000; t += 300)
    f.update((t / 300) % 2 ? State::NoBattery : State::Charging, t);
  CHECK(f.state() == State::Charging);
  CHECK(!f.takeChanged());
  // ueber den millis-Ueberlauf
  f.reset(0xFFFFFF00u);
  f.update(State::Full, 0xFFFFFF00u);
  CHECK(f.update(State::Full, 0xFFFFFF00u + STABLE_MS) == State::Full);
}

static void testTexts() {
  CHECK(std::strcmp(toastText(State::Charging), "Lädt") == 0);
  CHECK(std::strcmp(toastText(State::Full), "Akku voll") == 0);
  CHECK(toastText(State::NoUsb) == nullptr);
  CHECK(std::strcmp(key(State::NoBattery), "nobattery") == 0);
}

int main() {
  testDecode();
  testFilter();
  testTexts();
  return finish("charge_core_test");
}
