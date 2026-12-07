// Unit-Tests fuer die Bedienung mit zwei Tasten (Menue, Info, Ziel-Editor).
#include "check.h"
#include "menu_core.h"

using namespace menu;
using keys::Ev;

static Ctx ctx() {
  Ctx c = {};
  c.idle = true;
  c.canPlay = true;
  c.goal = 100.0f;
  c.goalMin = 11.0f;
  c.goalMax = 5000.0f;
  c.soundLevel = 2;
  c.ledLevel = 60;
  return c;
}

static void testGame() {
  Controller m;
  Ctx c = ctx();
  CHECK(m.onKey(Ev::ShortL, c, 0).act == Act::Tare);
  CHECK(m.onKey(Ev::Both, c, 0).act == Act::PowerOff);
  // nicht in Ruhe: nur Tara
  c.idle = false;
  CHECK(m.onKey(Ev::ShortR, c, 0).act == Act::None && m.state() == State::Game);
  CHECK(m.onKey(Ev::HoldR, c, 0).act == Act::None && m.state() == State::Game);
  CHECK(m.onKey(Ev::HoldL, c, 0).act == Act::None && m.state() == State::Game);
  CHECK(m.onKey(Ev::ShortL, c, 0).act == Act::Tare);
}

static void testInfo() {
  Controller m;
  Ctx c = ctx();
  m.onKey(Ev::ShortR, c, 0);
  CHECK(m.state() == State::Info && m.page() == Page::Best);
  m.onKey(Ev::ShortR, c, 100);
  m.onKey(Ev::ShortR, c, 200);
  m.onKey(Ev::ShortR, c, 300);
  CHECK(m.page() == Page::Levels);
  m.onKey(Ev::ShortR, c, 400); // ohne Verlauf: Recent uebersprungen
  CHECK(m.page() == Page::Battery);
  m.onKey(Ev::ShortR, c, 500); // ohne AP: Ende
  CHECK(m.state() == State::Game);
  // mit Verlauf und AP
  c.hasRecent = c.apOn = true;
  m.onKey(Ev::ShortR, c, 0);
  for (int i = 0; i < 4; i++)
    m.onKey(Ev::ShortR, c, 0);
  CHECK(m.page() == Page::Recent);
  m.onKey(Ev::ShortR, c, 0);
  m.onKey(Ev::ShortR, c, 0);
  CHECK(m.page() == Page::Wifi);
  // L kurz: zurueck ohne Tara
  CHECK(m.onKey(Ev::ShortL, c, 0).act == Act::None && m.state() == State::Game);
  // Zeitablauf
  m.onKey(Ev::ShortR, c, 1000);
  m.tick(c, 1000 + INFO_MS - 1);
  CHECK(m.state() == State::Info);
  m.tick(c, 1000 + INFO_MS);
  CHECK(m.state() == State::Game);
}

static void testMenu() {
  Controller m;
  Ctx c = ctx();
  Action a = m.onKey(Ev::HoldR, c, 0);
  CHECK(a.suppress && m.state() == State::Menu && m.item() == Item::Mode);
  CHECK(m.onKey(Ev::ShortL, c, 0).act == Act::NextMode);
  for (int i = 0; i < 2; i++)
    m.onKey(Ev::ShortR, c, 0);
  CHECK(m.item() == Item::GoalUnit);
  CHECK(m.onKey(Ev::ShortL, c, 0).act == Act::ToggleGoalUnit);
  while (m.item() != Item::Sound)
    m.onKey(Ev::ShortR, c, 0);
  a = m.onKey(Ev::ShortL, c, 0);
  CHECK(a.act == Act::SetSound && a.value == 0.0f); // laut → aus
  m.onKey(Ev::ShortR, c, 0);
  a = m.onKey(Ev::ShortL, c, 0);
  CHECK(a.act == Act::SetLight && a.value == 80.0f);
  m.onKey(Ev::ShortR, c, 0);
  CHECK(m.item() == Item::Info && m.onKey(Ev::ShortL, c, 0).act == Act::None);
  m.onKey(Ev::ShortR, c, 0);
  CHECK(m.onKey(Ev::ShortL, c, 0).act == Act::PowerOff);
  m.onKey(Ev::ShortR, c, 0); // Ringschluss
  CHECK(m.item() == Item::Mode);
  // L halten schliesst
  CHECK(m.onKey(Ev::HoldL, c, 0).suppress && m.state() == State::Game);
  // Zeitablauf
  m.onKey(Ev::HoldR, c, 5000);
  m.tick(c, 5000 + MENU_MS);
  CHECK(m.state() == State::Game);
  // Spiel startet (nicht mehr in Ruhe): Menue zu
  m.onKey(Ev::HoldR, c, 0);
  c.idle = false;
  m.tick(c, 10);
  CHECK(m.state() == State::Game);
}

static void testGoalEdit() {
  Controller m;
  Ctx c = ctx();
  CHECK(m.onKey(Ev::HoldL, c, 0).suppress);
  CHECK(m.state() == State::GoalEdit && m.editValue() == 100.0f);
  m.onKey(Ev::ShortR, c, 100);
  m.onKey(Ev::ShortR, c, 200);
  m.onKey(Ev::ShortL, c, 300);
  CHECK(m.editValue() == 101.0f);
  // halten: erst 1er, nach FAST_AFTER Wiederholungen 10er
  m.onKey(Ev::HoldR, c, 400);
  for (int i = 0; i < FAST_AFTER; i++)
    m.onKey(Ev::RepeatR, c, 500);
  CHECK(m.editValue() == 112.0f);
  m.onKey(Ev::RepeatR, c, 600);
  CHECK(m.editValue() == 122.0f);
  // Grenzen
  for (int i = 0; i < 600; i++)
    m.onKey(Ev::RepeatR, c, 700);
  CHECK(m.editValue() == 5000.0f);
  // Uebernahme nach EDIT_COMMIT_MS, zurueck ins Spiel
  CHECK(m.tick(c, 700 + EDIT_COMMIT_MS - 1).act == Act::None);
  Action a = m.tick(c, 700 + EDIT_COMMIT_MS);
  CHECK(a.act == Act::SetGoal && a.value == 5000.0f);
  CHECK(m.state() == State::Game);
  // unveraendert: nichts
  m.onKey(Ev::HoldL, c, 0);
  CHECK(m.tick(c, EDIT_COMMIT_MS).act == Act::None);
  // aus dem Menue: zurueck ins Menue; Prozent in 1er-Schritten, min
  c.percent = true;
  c.goal = 3.0f;
  c.goalMin = 1.0f;
  c.goalMax = 100.0f;
  m.onKey(Ev::HoldR, c, 0);
  m.onKey(Ev::ShortR, c, 0);
  CHECK(m.item() == Item::Goal);
  m.onKey(Ev::ShortL, c, 0);
  CHECK(m.state() == State::GoalEdit);
  for (int i = 0; i < 5; i++)
    m.onKey(Ev::ShortL, c, 0);
  CHECK(m.editValue() == 1.0f);
  a = m.tick(c, EDIT_COMMIT_MS);
  CHECK(a.act == Act::SetGoal && a.value == 1.0f && m.state() == State::Menu);
  // Standard-Modus: kein Ziel-Editor
  Controller s;
  c.canPlay = false;
  s.onKey(Ev::HoldL, c, 0);
  CHECK(s.state() == State::Game);
}

static void testHelpers() {
  CHECK(nextSound(0) == 1 && nextSound(1) == 2 && nextSound(2) == 0);
  CHECK(nextLight(0) == 20 && nextLight(60) == 80 && nextLight(100) == 0);
  CHECK(nextLight(55) == 60);
}

int main() {
  testGame();
  testInfo();
  testMenu();
  testGoalEdit();
  testHelpers();
  return finish("menu_core_test");
}
