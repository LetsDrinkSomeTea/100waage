#include "menu_core.h"

namespace menu {

namespace {

constexpr Action NONE = {Act::None, 0.0f, false};

Action act(Act a, float v = 0.0f, bool suppress = false) {
  return {a, v, suppress};
}

} // namespace

uint8_t nextSound(uint8_t level) {
  return (uint8_t)(level >= 2 ? 0 : level + 1);
}

uint8_t nextLight(uint8_t level) {
  if (level >= 100)
    return 0;
  return (uint8_t)((level / 20 + 1) * 20);
}

const char *itemTitle(Item i) {
  switch (i) {
  case Item::Mode:
    return "Modus";
  case Item::Goal:
    return "Ziel";
  case Item::GoalUnit:
    return "Ziel in";
  case Item::Random:
    return "Zufall";
  case Item::Classic:
    return "Klassik";
  case Item::Glass:
    return "Glas";
  case Item::Wifi:
    return "WLAN";
  case Item::Sound:
    return "Ton";
  case Item::Light:
    return "Licht";
  case Item::Info:
    return "Info";
  case Item::PowerOff:
    return "Ausschalten";
  }
  return "";
}

const char *soundName(uint8_t level) {
  return level == 0 ? "aus" : (level == 1 ? "leise" : "laut");
}

void Controller::close() {
  state_ = State::Game;
  repeats_ = 0;
}

void Controller::enterEdit(const Ctx &c, State back, uint32_t now) {
  back_ = back;
  state_ = State::GoalEdit;
  edit_ = c.goal;
  repeats_ = 0;
  last_ = now;
}

bool Controller::nextPage(const Ctx &c) {
  for (;;) {
    if (page_ == Page::Wifi)
      return false;
    page_ = (Page)((uint8_t)page_ + 1);
    if (page_ == Page::Recent && !c.hasRecent)
      continue;
    if (page_ == Page::Wifi && !c.apOn)
      return false;
    return true;
  }
}

void Controller::step(const Ctx &c, int dir, bool repeat) {
  repeats_ = repeat ? repeats_ + 1 : 0;
  const bool fast = repeats_ > FAST_AFTER;
  float s = c.percent ? (fast ? 5.0f : 1.0f) : (fast ? 10.0f : 1.0f);
  float v = edit_ + dir * s;
  if (v < c.goalMin)
    v = c.goalMin;
  if (v > c.goalMax)
    v = c.goalMax;
  edit_ = v;
}

Action Controller::itemAction(const Ctx &c, uint32_t now) {
  switch (item_) {
  case Item::Mode:
    return act(Act::NextMode);
  case Item::Goal:
    if (c.canPlay)
      enterEdit(c, State::Menu, now);
    return NONE;
  case Item::GoalUnit:
    return act(Act::ToggleGoalUnit);
  case Item::Random:
    return act(Act::ToggleRandom);
  case Item::Classic:
    return act(Act::Classic);
  case Item::Glass:
    return act(Act::NextGlass);
  case Item::Wifi:
    return act(Act::ToggleWifi);
  case Item::Sound:
    return act(Act::SetSound, nextSound(c.soundLevel));
  case Item::Light:
    return act(Act::SetLight, nextLight(c.ledLevel));
  case Item::Info:
    return NONE;
  case Item::PowerOff:
    return act(Act::PowerOff);
  }
  return NONE;
}

Action Controller::onKey(keys::Ev e, const Ctx &c, uint32_t now) {
  using keys::Ev;
  if (e == Ev::None)
    return NONE;
  if (e == Ev::Both) {
    close();
    return act(Act::PowerOff, 0.0f, true);
  }
  // Ausserhalb der Ruhe gibt es nur Tara (und Ausschalten)
  if (!c.idle && state_ != State::Game)
    close();
  last_ = now;

  switch (state_) {
  case State::Game:
  case State::Info:
    switch (e) {
    case Ev::ShortL:
      if (state_ == State::Info) {
        state_ = State::Game;
        return NONE;
      }
      return act(Act::Tare);
    case Ev::ShortR:
      if (!c.idle)
        return NONE;
      if (state_ == State::Game) {
        state_ = State::Info;
        page_ = Page::Best;
      } else if (!nextPage(c)) {
        state_ = State::Game;
      }
      return NONE;
    case Ev::HoldL:
      if (!c.idle || !c.canPlay)
        return NONE;
      enterEdit(c, State::Game, now);
      return act(Act::None, 0.0f, true);
    case Ev::HoldR:
      if (!c.idle)
        return NONE;
      state_ = State::Menu;
      item_ = Item::Mode;
      return act(Act::None, 0.0f, true);
    default:
      return NONE;
    }

  case State::Menu:
    switch (e) {
    case Ev::ShortR:
      item_ = (Item)(((uint8_t)item_ + 1) % ITEM_COUNT);
      return NONE;
    case Ev::ShortL:
      return itemAction(c, now);
    case Ev::HoldL:
      close();
      return act(Act::None, 0.0f, true);
    default:
      return NONE;
    }

  case State::GoalEdit:
    switch (e) {
    case Ev::ShortL:
    case Ev::HoldL:
      step(c, -1, false);
      break;
    case Ev::RepeatL:
      step(c, -1, true);
      break;
    case Ev::ShortR:
    case Ev::HoldR:
      step(c, +1, false);
      break;
    case Ev::RepeatR:
      step(c, +1, true);
      break;
    default:
      break;
    }
    return NONE;
  }
  return NONE;
}

Action Controller::tick(const Ctx &c, uint32_t now) {
  const uint32_t idleMs = now - last_;
  switch (state_) {
  case State::Game:
    break;
  case State::Info:
    if (!c.idle || idleMs >= INFO_MS)
      state_ = State::Game;
    break;
  case State::Menu:
    if (!c.idle || idleMs >= MENU_MS)
      close();
    break;
  case State::GoalEdit:
    if (!c.idle) {
      close();
      break;
    }
    if (idleMs >= EDIT_COMMIT_MS) {
      state_ = back_;
      last_ = now;
      if (edit_ != c.goal)
        return act(Act::SetGoal, edit_);
    }
    break;
  }
  return NONE;
}

} // namespace menu
