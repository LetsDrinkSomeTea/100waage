#include "charge.h"
#include "board.h"
#include <Arduino.h>

constexpr uint32_t POLL_MS = 100;

static charge::Filter filter;
static uint32_t lastPoll = 0;

void charge_begin(uint32_t now) {
  filter.reset(now);
  // Kein interner Pull: der Teiler auf der Platine legt den Pegel fest
  pinMode(pins::CHRG, INPUT);
  pinMode(pins::STDBY, INPUT);
  lastPoll = now - POLL_MS;
}

void charge_poll(uint32_t now) {
  if ((uint32_t)(now - lastPoll) < POLL_MS)
    return;
  lastPoll = now;
  filter.update(charge::decode(digitalRead(pins::CHRG) == HIGH,
                               digitalRead(pins::STDBY) == HIGH),
                now);
}

charge::State charge_state() { return filter.state(); }

uint32_t charge_since() { return filter.since(); }

bool charge_takeChanged() { return filter.takeChanged(); }
