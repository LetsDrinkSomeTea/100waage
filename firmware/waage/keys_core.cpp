#include "keys_core.h"

namespace keys {

static_assert(DEBOUNCE_MS < MIN_PRESS_MS && MIN_PRESS_MS < OVERLAY_MS &&
                  OVERLAY_MS < DEFAULT_HOLD_MS && DEFAULT_HOLD_MS < BOTH_MS,
              "Zeiten muessen aufsteigend sein");

namespace {

// Vergangene Zeit seit t, ueberlaufsicher; veraltetes t zaehlt als 0
uint32_t since(uint32_t now, uint32_t t) {
  uint32_t d = now - t;
  return d > 0x7FFFFFFFu ? 0 : d;
}

} // namespace

void Pad::begin(bool lAtBoot, bool rAtBoot, uint32_t now) {
  l_ = Key();
  r_ = Key();
  l_.raw = l_.down = l_.ignore = lAtBoot;
  r_.raw = r_.down = r_.ignore = rAtBoot;
  l_.rawSince = l_.since = r_.rawSince = r_.since = now;
  chord_ = bothFired_ = false;
  edge_ = press_ = false;
}

bool Pad::debounce(Key &k, bool level, uint32_t now) {
  if (level != k.raw) {
    k.raw = level;
    k.rawSince = now;
  }
  if (k.raw == k.down || since(now, k.rawSince) < DEBOUNCE_MS)
    return false;
  // Zeitpunkt = Beginn des stabilen Pegels (Haltedauer ohne Entprellzeit)
  k.down = k.raw;
  edge_ = true;
  if (k.down) {
    k.since = k.rawSince;
    k.held = false;
    if (!k.ignore)
      press_ = true;
  }
  return true;
}

Ev Pad::single(Key &k, bool released, Ev shortEv, Ev holdEv, Ev repEv,
               uint32_t now) {
  if (released) {
    const bool wasIgnored = k.ignore;
    k.ignore = false;
    if (wasIgnored || k.held || chord_)
      return Ev::None;
    return since(k.rawSince, k.since) < MIN_PRESS_MS ? Ev::None : shortEv;
  }
  if (!k.down || k.ignore || chord_)
    return Ev::None;
  const uint32_t held = since(now, k.since);
  if (!k.held) {
    if (held < holdMs_)
      return Ev::None;
    k.held = true;
    k.lastRep = now + REPEAT_DELAY_MS - REPEAT_MS;
    return holdEv;
  }
  if (since(now, k.lastRep) >= REPEAT_MS) { // lastRep in der Zukunft: 0
    k.lastRep = now;
    return repEv;
  }
  return Ev::None;
}

Ev Pad::update(bool l, bool r, uint32_t now) {
  const bool lEdge = debounce(l_, l, now);
  const bool rEdge = debounce(r_, r, now);

  // Akkord: beide unten, keine hat schon gehalten, keine ignoriert
  if (!chord_ && l_.down && r_.down && !l_.held && !r_.held && !l_.ignore &&
      !r_.ignore) {
    chord_ = true;
    bothFired_ = false;
    // ab dem spaeteren Beruehren (ueberlaufsicher verglichen)
    chordSince_ = (int32_t)(l_.since - r_.since) < 0 ? r_.since : l_.since;
  }

  Ev e = single(l_, lEdge && !l_.down, Ev::ShortL, Ev::HoldL, Ev::RepeatL, now);
  Ev er =
      single(r_, rEdge && !r_.down, Ev::ShortR, Ev::HoldR, Ev::RepeatR, now);
  if (e == Ev::None)
    e = er;

  if (chord_) {
    if (!l_.down && !r_.down) {
      chord_ = false;
    } else if (!bothFired_ && l_.down && r_.down &&
               since(now, chordSince_) >= BOTH_MS) {
      bothFired_ = true;
      return Ev::Both;
    }
  }
  return e;
}

void Pad::suppress() {
  if (l_.down)
    l_.ignore = true;
  if (r_.down)
    r_.ignore = true;
}

bool Pad::takeEdge() {
  bool e = edge_;
  edge_ = false;
  return e;
}

bool Pad::takePress() {
  bool p = press_;
  press_ = false;
  return p;
}

Progress Pad::progress(uint32_t now) const {
  Progress p = {Holding::None, 0, 0};
  if (chord_) {
    if (bothFired_ || !l_.down || !r_.down)
      return p;
    p.what = Holding::Both;
    p.heldMs = since(now, chordSince_);
    p.targetMs = BOTH_MS;
  } else if (l_.down && !l_.ignore && !l_.held) {
    p.what = Holding::L;
    p.heldMs = since(now, l_.since);
    p.targetMs = holdMs_;
  } else if (r_.down && !r_.ignore && !r_.held) {
    p.what = Holding::R;
    p.heldMs = since(now, r_.since);
    p.targetMs = holdMs_;
  } else {
    return p;
  }
  if (p.heldMs < OVERLAY_MS)
    p.what = Holding::None;
  return p;
}

} // namespace keys
