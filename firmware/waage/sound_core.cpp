#include "sound_core.h"
#include "config_core.h"

namespace sound {

namespace {

const Pattern CLICK = {1, {{F_HIGH, 8}}};
const Pattern HOLD = {1, {{F_HIGH, 30}}};
const Pattern READY = {1, {{F_MID, 60}}};
const Pattern COUNT = {1, {{F_MID, 100}}};
const Pattern GO = {1, {{F_HIGH, 400}}};
const Pattern GOOD = {
    5, {{F_HIGH, 80}, {0, 60}, {F_HIGH, 80}, {0, 60}, {F_HIGH, 200}}};
const Pattern OK = {1, {{F_HIGH, 120}}};
const Pattern BAD = {1, {{F_LOW, 300}}};
const Pattern CHARGE_IN = {3, {{F_MID, 60}, {0, 40}, {F_HIGH, 60}}};
const Pattern CHARGE_FULL = {3, {{F_HIGH, 80}, {0, 80}, {F_HIGH, 80}}};
const Pattern LOW_BATT = {3, {{F_LOW, 120}, {0, 100}, {F_LOW, 120}}};

} // namespace

const Pattern &pattern(Cue c) {
  switch (c) {
  case Cue::Click:
    return CLICK;
  case Cue::Hold:
    return HOLD;
  case Cue::Ready:
    return READY;
  case Cue::Count:
    return COUNT;
  case Cue::Go:
    return GO;
  case Cue::Good:
    return GOOD;
  case Cue::Ok:
    return OK;
  case Cue::Bad:
    return BAD;
  case Cue::ChargeIn:
    return CHARGE_IN;
  case Cue::ChargeFull:
    return CHARGE_FULL;
  case Cue::LowBatt:
    return LOW_BATT;
  }
  return CLICK;
}

uint8_t eventBit(Cue c) {
  switch (c) {
  case Cue::Click:
  case Cue::Hold:
    return cfg::SND_KEYS;
  case Cue::Ready:
  case Cue::Count:
  case Cue::Go:
    return cfg::SND_START;
  case Cue::Good:
  case Cue::Ok:
  case Cue::Bad:
    return cfg::SND_RESULT;
  case Cue::ChargeIn:
  case Cue::ChargeFull:
    return cfg::SND_CHARGE;
  case Cue::LowBatt:
    return cfg::SND_LOWBATT;
  }
  return 0;
}

void Player::play(Cue c, uint32_t now) {
  p_ = &pattern(c);
  step_ = 0;
  stepSince_ = now;
  active_ = p_->n > 0;
}

uint16_t Player::update(uint32_t now) {
  if (!active_)
    return 0;
  while ((uint32_t)(now - stepSince_) >= p_->s[step_].ms) {
    stepSince_ += p_->s[step_].ms;
    if (++step_ >= p_->n) {
      active_ = false;
      return 0;
    }
  }
  return p_->s[step_].hz;
}

} // namespace sound
