#include "charge_core.h"

namespace charge {

State decode(bool chrgHigh, bool stdbyHigh) {
  if (!chrgHigh && stdbyHigh)
    return State::Charging;
  if (chrgHigh && !stdbyHigh)
    return State::Full;
  if (chrgHigh && stdbyHigh)
    return State::NoBattery;
  return State::NoUsb;
}

void Filter::reset(uint32_t now) {
  state_ = raw_ = State::Unknown;
  rawSince_ = stateSince_ = now;
  changed_ = false;
}

State Filter::update(State raw, uint32_t now) {
  if (raw != raw_) {
    raw_ = raw;
    rawSince_ = now;
  }
  if (raw_ != state_ && (uint32_t)(now - rawSince_) >= STABLE_MS) {
    if (state_ != State::Unknown)
      changed_ = true;
    state_ = raw_;
    stateSince_ = rawSince_;
  }
  return state_;
}

bool Filter::takeChanged() {
  bool c = changed_;
  changed_ = false;
  return c;
}

const char *toastText(State s) {
  switch (s) {
  case State::Charging:
    return "Lädt";
  case State::Full:
    return "Akku voll";
  default:
    return nullptr;
  }
}

const char *key(State s) {
  switch (s) {
  case State::Unknown:
    return "unknown";
  case State::NoUsb:
    return "none";
  case State::Charging:
    return "charging";
  case State::Full:
    return "full";
  case State::NoBattery:
    return "nobattery";
  }
  return "unknown";
}

} // namespace charge
