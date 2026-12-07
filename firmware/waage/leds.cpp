#include "leds.h"
#include "board.h"
#include <Arduino.h>

// WS2812-Timing bei 10 MHz RMT-Takt (0,1 us je Tick)
constexpr uint32_t RMT_HZ = 10000000;
constexpr uint16_t T0H = 4, T0L = 8; // 0,4 / 0,8 us
constexpr uint16_t T1H = 8, T1L = 4; // 0,8 / 0,4 us
// nach dem Einschalten der Versorgung kurz warten, bis die LEDs bereit sind
constexpr uint32_t POWER_UP_US = 200;

static bool ready = false, powered = false;
static led::Frame last;
static bool haveLast = false;

void leds_begin() {
  pinMode(pins::LED_EN, OUTPUT);
  digitalWrite(pins::LED_EN, LOW); // aus
  ready = rmtInit(pins::LED_DIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, RMT_HZ);
  haveLast = false;
  powered = false;
}

static void power(bool on) {
  if (on == powered)
    return;
  powered = on;
  digitalWrite(pins::LED_EN, on ? HIGH : LOW);
  if (on)
    delayMicroseconds(POWER_UP_US);
}

static void send(const led::Frame &f) {
  rmt_data_t data[led::COUNT * 24];
  int i = 0;
  for (int n = 0; n < led::COUNT; n++) {
    // WS2812: Reihenfolge G, R, B, hoechstes Bit zuerst
    const uint8_t bytes[3] = {f.c[n].g, f.c[n].r, f.c[n].b};
    for (uint8_t b : bytes) {
      for (int bit = 7; bit >= 0; bit--) {
        bool one = (b >> bit) & 1;
        data[i].level0 = 1;
        data[i].duration0 = one ? T1H : T0H;
        data[i].level1 = 0;
        data[i].duration1 = one ? T1L : T0L;
        i++;
      }
    }
  }
  rmtWrite(pins::LED_DIN, data, i, RMT_WAIT_FOR_EVER);
}

void leds_show(const led::Frame &f) {
  if (!ready)
    return;
  if (haveLast && led::same(f, last))
    return;
  last = f;
  haveLast = true;
  if (!f.on) {
    // dunkel schicken, dann Versorgung (und damit den Pegelwandler U8) abschalten
    led::Frame dark = {};
    if (powered)
      send(dark);
    power(false);
    return;
  }
  power(true);
  send(f);
}

void leds_off() {
  led::Frame dark = {};
  leds_show(dark);
}
