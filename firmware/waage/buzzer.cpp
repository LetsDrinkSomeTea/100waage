#include "buzzer.h"
#include "board.h"
#include <Arduino.h>

constexpr uint8_t RES_BITS = 8;
// Tastverhaeltnis je Lautstaerke: 50 % ist am lautesten, kurze Pulse leiser
constexpr uint32_t DUTY[3] = {0, 10, 128};

static sound::Player player;
static bool ready = false;
static uint8_t level = 2, mask = 0xFF;
static uint16_t current = 0;

void buzzer_begin(uint8_t lvl, uint8_t msk) {
  pinMode(pins::BUZZER, OUTPUT);
  digitalWrite(pins::BUZZER, LOW);
  ready = ledcAttach(pins::BUZZER, sound::F_HIGH, RES_BITS);
  if (ready)
    ledcWrite(pins::BUZZER, 0);
  buzzer_configure(lvl, msk);
}

void buzzer_configure(uint8_t lvl, uint8_t msk) {
  level = lvl > 2 ? 2 : lvl;
  mask = msk;
  if (level == 0)
    buzzer_off();
}

void buzzer_play(sound::Cue c, uint32_t now) {
  if (!ready || level == 0 || !(mask & sound::eventBit(c)))
    return;
  player.play(c, now);
  current = 0xFFFF; // neu ansetzen, auch bei gleicher Frequenz
  buzzer_poll(now);
}

void buzzer_poll(uint32_t now) {
  if (!ready)
    return;
  uint16_t hz = player.update(now);
  if (hz == current)
    return;
  current = hz;
  if (hz == 0) {
    ledcWrite(pins::BUZZER, 0);
  } else {
    ledcChangeFrequency(pins::BUZZER, hz, RES_BITS);
    ledcWrite(pins::BUZZER, DUTY[level]);
  }
}

void buzzer_off() {
  if (!ready)
    return;
  player = sound::Player();
  current = 0;
  ledcWrite(pins::BUZZER, 0);
}
